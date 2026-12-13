# Consultation authorization

Patients may read their own records. A doctor may read or change the clinical records for an assigned patient only after that patient activates sharing for a booked consultation. Sharing opens at the booked start and expires one hour later. The patient may revoke it; an expired, revoked, cancelled, unshared or future appointment does not authorize a doctor. Decoding the MEDIID QR code reveals an identifier only.

Startup creates an additive consultation-access table, without altering existing appointments or granting access from old bookings. Its record ties activation, expiry and revocation timestamps to the appointment (which identifies both parties). This is a grant audit trail, not a log of every read.

The API applies the same check to record listings, direct documents, encounters, prescriptions, vitals, evidence retrieval and summary operations. Approval still requires the draft's author. A draft stays private until approved.
