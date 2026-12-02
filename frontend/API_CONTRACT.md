# VetSight AI: API contract (frontend ⇄ FastAPI)

Base URL: `VITE_API_BASE_URL` (example `https://host/api/v1`). JSON, `camelCase`, dates in ISO-8601 UTC, ids as strings (`_id`).
Auth: `Authorization: Bearer <JWT>`. A `401` makes the app log the user out.
The UI is written against these shapes. Field names follow the MongoDB collections in `VetSight_AI_MongoDB_Schema_v2.md`.

## Errors

Return FastAPI `HTTPException` with either a string or an object (preferred, so the UI can show a translated message):

```json
{ "detail": { "code": "invalid_credentials", "message": "Incorrect email or password." } }
```

Codes the UI translates: `invalid_credentials`, `account_pending`, `account_blocked`, `account_rejected`, `email_exists`, `otp_invalid`, `otp_expired`, `slot_unavailable`, `farm_address_required`, `not_found`, `invalid_input`.
Any other error shows `detail` text (or a generic message).

## Shared values

- **Districts**: `region` is one of the ids in `src/data/punjab.js` (e.g. `Lahore`, `Chiniot`, `RahimYarKhan`, `DGKhan`, `MandiBahauddin`, `NankanaSahib`, `TobaTekSingh`). Use those exact ids in `users.location.region`, `farms.region`, `riskPredictions.region`.
- **Gender** (detection form): `female`, `male`.
- **Diseases**: `LSD`, `FMD`, `Pinkeye`, `Ringworm`, `Mange`, `Healthy`.
- **Risk levels**: `Low`, `Medium`, `High`.
- **Roles**: `farmer`, `vet`, `admin`. **User status**: `active`, `pending`, `blocked`, `rejected`.
- **Appointment type**: `farm-visit`, `in-person`. **Appointment status**: `requested`, `confirmed`, `rescheduled`, `completed`, `cancelled`.
- **Health record status**: `active`, `healthy`, `recovered`, `referred`.

## Auth and profile

| Call | Body | Response |
|---|---|---|
| `POST /auth/register` | `{role, firstName, lastName, email, phone?, region, password}` | `{email, expiresInSeconds: 300}` (send OTP by email; store the pending signup) |
| `POST /auth/verify-otp` | `{email, otp}` | `{token, user}` for farmers. `{pendingApproval: true}` for vets (status `pending`) |
| `POST /auth/resend-otp` | `{email}` | `{email, expiresInSeconds}` |
| `POST /auth/login` | `{email, password}` | `{token, user}`. Errors `invalid_credentials`, `account_pending`, `account_blocked`, `account_rejected` |
| `GET /auth/me` | none | `user` |
| `PATCH /users/me` | `{name, phone, region, specialty?, clinicAddress?, address?}` | `user` |
| `PUT /users/me/availability` (vet) | `{availableSlots: [ISO date, …]}` | `user` |

`user` = `{_id, role, name, email, phone, status, createdAt, location:{type:'Point', coordinates:[lng,lat], region}, …role fields}`; never return `passwordHash`.
Vet fields: `specialty`, `clinicAddress`, `availableSlots`.

## Farms (farmer; a farmer can have many)

| Call | Body | Response |
|---|---|---|
| `GET /farms` | none | `[ {_id, ownerId, femaleCount, maleCount, cattleCount, region, address, createdAt} ]` (own farms) |
| `POST /farms` / `PUT /farms/{id}` | `{femaleCount, maleCount, region, address}`; counts are whole numbers ≥ 0 with a total of at least 1; `address` required, at least 5 characters. The server stores `cattleCount = femaleCount + maleCount` | farm |
| `DELETE /farms/{id}` | none | `{ok:true}` |

`cattleCount` is the total number of animals (female + male). There are no animal profiles and no breed or animal type: each disease check carries its own animal details (below).

## Detection and health records

| Call | Body | Response |
|---|---|---|
| `POST /detections` (multipart) | `farmId`, `ageYears` (0 to 30), `gender` (`female`\|`male`), `weightKg?`, `image` (PNG/JPG, ≤ 10 MB) | **Recognised:** saved health record `{_id, farmId, imageId, ageYears, gender, weightKg, diagnosis:{disease, imageUrl, modelVersion}, treatmentInfo, status, referredToDoctor, createdAt}`. **No supported disease found:** `{outOfScope:true, reason:'out_of_scope'}` (HTTP 200, nothing saved) |
| `GET /health-records?farmId=` | none | Farmer: records of own farms. **Vet:** only records linked (`healthRecordId`) to one of the vet's appointments. Newest first. Every record has a unique `imageId` (e.g. `IMG-7K2M9A`), generated when the image is analysed |
| `GET /diseases` | none | `[ {id, kind:'disease'|'healthy', name:{en,ur}, description:{en,ur}, symptoms:{en:[],ur:[]}, prevention:{en:[],ur:[]}, treatment:{en,ur}, medicineKeywords:[]} ]` |

## Chatbot

`POST /chat/message` body `{sessionId?, text, language:'en'|'ur', inputType:'text'|'voice', action?, diseaseId?}`
- text message → `{sessionId?, kind:'answer', text, diseaseId, prevention:[…], actions:['medicines','vets']}` or `{kind:'clarify', text, actions:['vets']}`
- `action:'medicines'` + `diseaseId` → `{kind:'medicines', text, medicines:['Medicine name', …]}`. **Names only**: no prices, shops, doses or notices. The frontend demo reads these from `medicineNames` in `src/data/diseases.js`
- `action:'vets'` → `{kind:'vets', text, vets:[vet]}`

The reply `text` must already be in the requested `language`, phrased as *possible* information (never a confirmed diagnosis, no dosage).

## Risk (scheduled job)

Predictions are produced by a **scheduled backend job** and stored. The app only reads them.

`GET /risk-predictions?region=&disease=` → `[ {_id, region, location, disease, riskLevel, probability (0 to 1), modelVersion, isStale, source:'live'|'cached', predictedAt} ]`.
- The map requests all districts at once (36 × 5 diseases) and refreshes every 5 minutes or on the Refresh button.
- `isStale: true` (for example the weather service was unavailable) makes the UI show "Using last known data".
- **Alerts:** when a prediction is `Medium` or `High` for a region, the job creates a `riskAlert` notification for each farmer with a farm in that region (use `farms.region`). Avoid repeating the same alert while the level is unchanged.

## Vets and appointments

| Call | Body | Response |
|---|---|---|
| `GET /vets?region=` | none | active vets sorted by distance from `region`: `{_id, name, specialty, clinicAddress, phone, location, availableSlots:[future ISO dates], distanceKm}` |
| `GET /appointments` | none | role-aware: farmer sees own, vet sees theirs. Each includes populated `farmerName`, `doctorName`, `clinicAddress`, `farmRegion`, `farmAddress`, `cattleCount`, `imageId`, `animal` (`{ageYears, gender, weightKg}` taken from the health record, or null), `diagnosis` (from `healthRecordId`), `hasPrescription`, plus `cancelReason`, `cancelledBy` (`farmer`\|`vet`) |
| `POST /appointments` | `{doctorId, farmId, healthRecordId?, appointmentType, scheduledAt}` | appointment. Slot must be in the vet's `availableSlots` (else `slot_unavailable`) and is removed from it. For `farm-visit` the farm must have an address (else `farm_address_required`). Notify the vet |
| `PATCH /appointments/{id}/status` | `{action, scheduledAt?, notes?, reason?}` | appointment. See actions below |
| `POST /appointments/{id}/prescription` (vet) | `{medicine:[{name, dosage, duration}], notes}` | prescription. Notify the farmer |
| `GET /prescriptions` | none | `[ {_id, appointmentId, farmId, medicine, notes, createdAt, doctorName} ]` |

**Actions:** `confirm` (vet), `reschedule` (vet, needs `scheduledAt`; status becomes `rescheduled` until the farmer accepts), `accept-reschedule` (farmer), `cancel` (vet or farmer, optional `reason`; frees the slot; notify the other party), `complete` (vet, optional `notes`).

## Marketplace

No endpoints. The Marketplace page is a static list of external Pakistani online shops in `src/data/vendors.js`; the Order button opens the shop's website. Removed from the previous contract: `/categories`, `/products`, `/orders`, `/orders/{id}/status`, `/admin/products`, `/admin/categories`, the `store` role and the `orderUpdate` / `newOrder` notifications.

## Notifications and feedback

- `GET /notifications` → `[ {_id, userId, type, message, isRead, createdAt} ]`. Types: `riskAlert`, `appointmentUpdate`, `prescription`, `newRequest`.
- `PATCH /notifications/{id}/read`, `PATCH /notifications/read-all`.
- `POST /feedback` `{rating:1-5, message}`.

## Admin (role `admin` only)

| Call | Notes |
|---|---|
| `GET /admin/stats` | `{users:{farmer,vet,admin}, pendingApprovals, farms, detections, appointments, diseaseDistribution:{LSD:n,…}, riskCounts:{Low,Medium,High}}` |
| `GET /admin/users` | all users (no password fields) |
| `PATCH /admin/users/{id}/status` | `{status}`. Approving a pending vet sets `active` |
| `DELETE /admin/users/{id}` | |
| `PUT /admin/diseases/{id}` | full disease object (see `/diseases`) |
| `GET /admin/feedback`, `PATCH /admin/feedback/{id}` | `{status:'new'|'resolved'}`. Items `{_id, userName, rating, message, status, createdAt}` |

Passwords must be hashed server-side (bcrypt/argon2); OTP expiry is 5 minutes.
