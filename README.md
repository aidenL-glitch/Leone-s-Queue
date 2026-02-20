# Barbershop Queue + Scheduling

## Architecture Overview

This project uses **FastAPI + React + Postgres** and is designed for production-style deployment with Docker Compose.

### Components

- **Frontend (React + Vite)**
  - Admin/Barber dashboard for queue actions, appointments, and fee alerts.
  - Public live queue page with anonymized names and mobile-friendly layout.
  - Polling every 5 seconds for public updates.
- **Backend (FastAPI)**
  - REST API with auto-generated OpenAPI docs at `/docs`.
  - JWT auth for admin/barber users.
  - Queue + scheduling endpoints, GHL webhooks, SMS hooks, and fee workflows.
  - ETA engine that factors queue load, service durations, cushion, appointments, breaks, and paused barbers.
- **Database (Postgres)**
  - SQL migration for core entities (users, barbers, queue entries, appointments, blocks, settings, fees).
  - Seed script loads 2 barbers and demo users.
- **Realtime strategy**
  - WebSocket endpoint (`/ws/queue`) exists for live pushes.
  - Public page uses reliable polling fallback.

### Core domain flows

1. **Walk-ins** join queue, receive SMS confirmation, and get ETA/position.
2. **Barber actions** move queue statuses (`waiting → ready → in_service → complete/no_show/cancelled`) and trigger SMS templates.
3. **Appointments** can be created/imported (including GHL webhook ingestion) and block barber availability.
4. **Break blocks/pauses** instantly affect ETA.
5. **No-show fee automation** applies fee after grace period and can be waived/paid via admin controls.

## Features Delivered

- Public queue link: `/public` (frontend) and `/public/queue` (API)
- Toggle for public queue visibility in settings (`public_queue_enabled`)
- Walk-in + appointment support
- Barber calendar block support via `barber_blocks`
- Configurable default duration, cushion, grace period, no-show fee
- Twilio SMS integration with STOP/START opt-out handling
- Fee records table and admin actions (waive/mark paid)
- GHL webhook endpoints:
  - `/webhooks/ghl/appointment-created`
  - `/webhooks/ghl/appointment-updated`
  - `/webhooks/ghl/appointment-cancelled`
  - `/webhooks/ghl/contact-joined-walkin`
- Docker Compose deployment
- ETA edge-case tests

## Setup

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`

Demo login: admin / admin123

## Deployment Guide

1. Set strong env values in `.env`.
2. Configure domain and reverse proxy (Nginx/Traefik) to frontend + backend.
3. Enable TLS.
4. Point GHL webhooks to backend URLs with `X-Webhook-Secret` header.
5. Set Twilio credentials and approved A2P sender.

## Webhook Examples

```bash
curl -X POST http://localhost:8000/webhooks/ghl/appointment-created \
  -H 'Content-Type: application/json' \
  -H 'X-Webhook-Secret: ghl-secret' \
  -d '{
    "external_id":"ghl-123",
    "customer_name":"Aiden Lee",
    "phone":"+15551234567",
    "barber_id":1,
    "start_time":"2026-01-01T14:00:00",
    "duration_minutes":45
  }'
```

## SMS Configuration

- Configure Twilio credentials in `.env`.
- Outbound templates are triggered on:
  - queue join
  - queue status set to READY
  - queue status set to COMPLETE (review link)
  - fee applied for no-show
- Inbound keyword handling endpoint: `/webhooks/sms/inbound`
  - STOP → opt-out
  - START → opt-in

## ETA Algorithm (summary)

For each waiting/ready walk-in:
1. Start from current UTC time.
2. Build each barber's next available pointer.
3. Shift pointer through scheduled appointments and break blocks.
4. Select assigned barber or earliest available non-paused barber.
5. Set entry ETA from pointer.
6. Advance pointer by `(service duration override or default) + cushion`.
7. Save updated ETAs.

This approach keeps ETAs responsive to queue updates, barber pauses, breaks, and imported appointments.
