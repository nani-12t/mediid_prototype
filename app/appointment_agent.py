"""Human-confirmed appointment discovery graph with optional LLM intent parsing."""

import json
import os
import re
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import TypedDict
from zoneinfo import ZoneInfo

from langgraph.graph import END, StateGraph

from .ai import llm_configured, ollama_generate


LOCAL_TZ = ZoneInfo("Asia/Kolkata")


class AgentState(TypedDict, total=False):
    message: str
    requested_doctor_id: str | None
    doctors: list[dict]
    available_slots: dict[str, list[dict]]
    doctor_id: str | None
    day: str | None
    period: str
    interpretation: str
    action: str
    appointments: list[dict]
    result: dict


def select_doctor(state: AgentState):
    requested = state.get("requested_doctor_id")
    doctors = state["doctors"]
    doctor = next((item for item in doctors if item["id"] == requested), None)
    if doctor is None and not requested:
        doctor = next((item for item in doctors if item["name"].lower() in state["message"].lower()), None)
    return {"doctor_id": doctor["id"] if doctor else None}


def interpret(state: AgentState):
    message = state["message"].lower()
    today = datetime.now(LOCAL_TZ).date()
    day = (today + timedelta(days=1)).isoformat() if "tomorrow" in message else today.isoformat() if "today" in message else None
    match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", message)
    if match:
        day = match.group()
    period = "afternoon" if "afternoon" in message else "morning" if "morning" in message else "any"
    source = "rules"
    action = "cancel" if message.startswith("cancel ") else "list" if message.startswith(("list ", "show my ")) else "discover"
    local_model = os.getenv("APPOINTMENT_OLLAMA_MODEL")
    if local_model and action == "discover":
        from httpx import HTTPError

        try:
            schema = {"type": "object", "additionalProperties": False, "required": ["day", "period"],
                      "properties": {"day": {"type": ["string", "null"]},
                                     "period": {"enum": ["morning", "afternoon", "any"]}}}
            prompt = (f"Extract a scheduling date as ISO YYYY-MM-DD or null, and time of day. "
                      f"Today in Asia/Kolkata is {today.isoformat()}. Scheduling request: {state['message']}")
            output = ollama_generate(local_model, prompt, output_format=schema)
            parsed = json.loads(output["message"]["content"])
            candidate_day, candidate_period = parsed["day"], parsed["period"]
            if output.get("done_reason") == "length" or candidate_period not in {"morning", "afternoon", "any"}:
                raise ValueError("Incomplete or invalid scheduling intent")
            if candidate_day is not None and date.fromisoformat(candidate_day).isoformat() != candidate_day:
                raise ValueError("Expected ISO date")
            if (day and day != candidate_day) or (period != "any" and period != candidate_period):
                raise ValueError("Model disagreed with an explicit date or period")
            day, period, source = candidate_day, candidate_period, "ollama"
        except (HTTPError, ValueError, TypeError, KeyError):
            pass
    elif state.get("doctor_id") and llm_configured() and action == "discover":
        from openai import APIError, OpenAI

        client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.getenv("LLM_BASE_URL") or None, timeout=20.0)
        try:
            response = client.chat.completions.create(
                model=os.environ["LLM_MODEL"], temperature=0,
                messages=[
                    {"role": "system", "content": f"Extract appointment intent as JSON only: {{\"day\": ISO date or null, \"period\": \"morning\", \"afternoon\" or \"any\"}}. Today in Asia/Kolkata is {today.isoformat()}. Do not book or cancel anything."},
                    {"role": "user", "content": state["message"]},
                ],
            )
            parsed = json.loads(response.choices[0].message.content or "")
            candidate_day = parsed["day"]
            candidate_period = parsed["period"]
            if candidate_day is not None and date.fromisoformat(candidate_day).isoformat() != candidate_day:
                raise ValueError("Expected an ISO calendar date")
            if candidate_period in {"morning", "afternoon", "any"}:
                day, period, source = candidate_day, candidate_period, "llm"
        except (APIError, ValueError, TypeError, KeyError, IndexError):
            pass
    return {"day": day, "period": period, "interpretation": source, "action": action}


def suggest(state: AgentState):
    doctor_id = state.get("doctor_id")
    action = state.get("action", "discover")
    if action in {"list", "cancel"}:
        rows = state.get("appointments", [])
        if action == "cancel":
            rows = [item for item in rows if item["status"] == "booked"
                    and item["starts_at"] > datetime.now(LOCAL_TZ)
                    and (not doctor_id or item["doctor_id"] == doctor_id)
                    and (not state.get("day") or item["starts_at"].astimezone(LOCAL_TZ).date().isoformat() == state["day"])]
        return {"result": {"message": "Select an appointment to confirm cancellation." if action == "cancel" and rows else "Your matching appointments." if rows else "No matching appointments.",
                           "suggestions": [], "appointments": rows, "action": action, "needs_doctor": False,
                           "interpretation": state["interpretation"]}}
    if not doctor_id:
        return {"result": {"message": "Choose a doctor to see available appointment times.", "suggestions": [], "needs_doctor": True, "interpretation": state.get("interpretation", "rules")}}
    choices = state["available_slots"].get(doctor_id, [])
    day = state.get("day")
    period = state.get("period", "any")
    if day:
        choices = [slot for slot in choices if datetime.fromisoformat(slot["starts_at"]).astimezone(LOCAL_TZ).date().isoformat() == day]
    if period != "any":
        choices = [slot for slot in choices if (datetime.fromisoformat(slot["starts_at"]).astimezone(LOCAL_TZ).hour < 12) == (period == "morning")]
    return {"result": {"message": "Select a time to confirm the booking." if choices else "No matching times in the next seven days.", "suggestions": choices[:5], "needs_doctor": False, "doctor_id": doctor_id, "interpretation": state.get("interpretation", "rules")}}


@lru_cache(maxsize=1)
def graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("select_doctor", select_doctor)
    workflow.add_node("interpret", interpret)
    workflow.add_node("suggest", suggest)
    workflow.set_entry_point("select_doctor")
    workflow.add_edge("select_doctor", "interpret")
    workflow.add_edge("interpret", "suggest")
    workflow.add_edge("suggest", END)
    return workflow.compile()


def find_appointments(message, requested_doctor_id, doctors, available_slots, appointments=()):
    state = graph().invoke({"message": message, "requested_doctor_id": requested_doctor_id, "doctors": doctors,
                            "available_slots": available_slots, "appointments": list(appointments)})
    return state["result"]
