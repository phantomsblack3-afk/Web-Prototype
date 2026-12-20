# ApnaCare - Voice-First Elder Care Companion (Hackathon Prototype)

## Run
1. pip install -r requirements.txt
2. python -m streamlit run apnacare_mobile.py   (use Chrome or Edge)
3. Home screen: tap "Load Full Demo Data (Hackathon Showcase)".

## Hands-free: "Hey ApnaCare"
- Tap START on the green bar under the menu and allow microphone + location.
- Say "Hey ApnaCare, what are my reminders?" or just "Hey ApnaCare" and wait for the beep.
- Emergency: "Hey ApnaCare, help me" (or just "help me" / "SOS" / "bachao").
  A 10-second countdown starts. Say "cancel" or tap "I am safe" to stop a false alarm.
- Only wake-word requests reach the app. Note: Chrome's speech engine sends audio to
  Google's speech service for transcription.

## SOS to family and hospital
- Set family and hospital phone numbers in Settings (demo data includes fictional ones).
- On SOS: the Family Dashboard is alerted and ApnaCare prepares a message with your
  Google Maps location. The hospital message also includes age, conditions, allergies
  and medicines. Tap Call / SMS / WhatsApp for each contact.
- Optional AUTOMATIC SMS (no taps): set these environment variables before starting:
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM
- A web app cannot place phone calls by itself. Always call 112 (emergency) or 108 (ambulance) in India.
