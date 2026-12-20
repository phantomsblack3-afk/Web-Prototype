"""SOS dispatch helpers for ApnaCare.

A browser app cannot silently place calls or texts. So ApnaCare does two things:
  1. Logs the SOS on the Family Dashboard and prepares one-tap Call / SMS / WhatsApp
     links with a ready-written message (including a Google Maps location link).
  2. If Twilio credentials exist in the environment, it ALSO sends the SMS
     automatically to every family contact and the hospital.
"""
import base64
import json
import os
import urllib.parse
import urllib.request
from urllib.parse import quote

EMERGENCY = '112'   # India unified emergency number
AMBULANCE = '108'   # India ambulance


def norm_phone(p):
    p = ''.join(ch for ch in (p or '') if ch.isdigit() or ch == '+')
    if p and not p.startswith('+') and len(p) == 10:
        p = '+91' + p
    return p


def valid_phone(p):
    digits = (p or '').replace('+', '')
    return digits.isdigit() and 7 <= len(digits) <= 15


def map_link(loc):
    return f'https://www.google.com/maps?q={loc[0]},{loc[1]}' if loc else ''


def hospital_link(loc=None):
    if loc:
        return f'https://www.google.com/maps/search/hospital/@{loc[0]},{loc[1]},14z'
    return 'https://www.google.com/maps/search/?api=1&query=' + quote('hospital near me')


def recipients(d):
    out = []
    if d.get('phone'):
        out.append({'role': 'Family', 'name': 'Family', 'phone': norm_phone(d['phone'])})
    for f in d.get('family', []):
        if f.get('phone'):
            out.append({'role': 'Family', 'name': f.get('name') or 'Family', 'phone': norm_phone(f['phone'])})
    h = d.get('hospital') or {}
    if h.get('phone'):
        out.append({'role': 'Hospital', 'name': h.get('name') or 'Hospital', 'phone': norm_phone(h['phone'])})
    return out


def build_message(d, loc, reason, role='Family'):
    name = d.get('name') or 'Your family member'
    msg = f'SOS from {name} (ApnaCare): I need urgent help.'
    if reason and 'button' not in reason.lower():
        msg += f' Reason: {reason[:80]}.'
    if role == 'Hospital':
        p = d.get('profile') or {}
        bits = []
        if p.get('age'):
            bits.append(f"Age {p['age']}")
        if p.get('conditions'):
            bits.append(f"Conditions: {p['conditions']}")
        if p.get('allergies'):
            bits.append(f"Allergies: {p['allergies']}")
        meds = ', '.join(m['name'] for m in d.get('medicines', [])[:4])
        if meds:
            bits.append(f'Medicines: {meds}')
        if bits:
            msg += ' ' + '. '.join(bits) + '.'
        if d.get('phone'):
            msg += f" Family contact: {norm_phone(d['phone'])}."
    msg += f' Location: {map_link(loc)}' if loc else ' Location not shared - please call me.'
    return msg


def sms_link(phone, body):
    return 'sms:' + phone + '?body=' + quote(body)


def wa_link(phone, body):
    return 'https://wa.me/' + phone.lstrip('+') + '?text=' + quote(body)


def twilio_configured():
    return all(os.getenv(k) for k in ('TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_FROM'))


def _twilio_sms(to, body):
    sid, tok, frm = os.getenv('TWILIO_ACCOUNT_SID'), os.getenv('TWILIO_AUTH_TOKEN'), os.getenv('TWILIO_FROM')
    url = f'https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json'
    data = urllib.parse.urlencode({'To': to, 'From': frm, 'Body': body}).encode()
    req = urllib.request.Request(url, data=data)
    req.add_header('Authorization', 'Basic ' + base64.b64encode(f'{sid}:{tok}'.encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return 200 <= r.status < 300, ''
    except Exception as e:  # network, auth, bad number...
        return False, str(e)[:60]


def dispatch(d, loc, reason, when, event_id):
    """Build the SOS event. Auto-sends SMS only when Twilio is configured."""
    results = []
    for r in recipients(d):
        body = build_message(d, loc, reason, r['role'])
        if twilio_configured():
            ok, err = _twilio_sms(r['phone'], body)
            status = 'sent' if ok else 'failed: ' + err
        else:
            status = 'ready'
        results.append({**r, 'body': body, 'status': status})
    return {'id': event_id, 'at': when, 'reason': reason, 'loc': list(loc) if loc else None,
            'auto': twilio_configured(), 'results': results}
