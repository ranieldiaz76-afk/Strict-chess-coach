# Strict Chess Coach — Android-friendly PWA

A mobile-first web app that analyzes publicly available Chess.com game archives and gives a strict training plan. It includes Progressive Web App (PWA) metadata so Android users can install it from Chrome after it is deployed to an HTTPS host.

## Run locally (for development)
Requires Python 3.10+.
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Android/Termux or macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000`.

## Install on Android
A locally running app on a computer/Termux is not automatically accessible as an internet app. To install on your Android phone from Chrome, deploy this project to a host that supports Python/Flask and HTTPS, then:
1. Open the deployed HTTPS URL in Chrome on Android.
2. Tap the three-dot menu.
3. Tap **Install app** or **Add to Home screen**.
4. Confirm. It will appear on your home screen.

## Deploy
Use any Python host that supports Flask and environment-based ports. The app runs with:
```bash
python app.py
```
For production, use a proper WSGI server such as Gunicorn (`gunicorn -w 2 -b 0.0.0.0:$PORT app:app`) and configure the host to provide HTTPS. Add `gunicorn` to requirements if using that command.

## What it analyzes
- Up to 120 recent public games
- Wins, draws, losses, White/Black split
- Time-control distribution
- Opening-related results when Chess.com metadata is available
- Strict training plan and loss-review queue

## Important limitations
- Uses Chess.com's public API. It does not log into your account, access private games, or need your password.
- It does not yet calculate reliable centipawn loss, blunder counts, or move-level engine evaluations. Those require Stockfish analysis of PGNs.
- Opening win rates are noisy and depend on opponent strength, color, time control, and sample size.
- The service worker caches static assets, not private reports or Chess.com responses.
