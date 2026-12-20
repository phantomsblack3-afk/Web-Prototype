import streamlit as st
import json, uuid, sqlite3, hashlib, io
from pathlib import Path
from datetime import datetime, date, time
from urllib.parse import quote
import streamlit.components.v1 as components

import time as _time
from assistant import answer
from voice_commands import route
import sos

st.set_page_config(
    page_title='ApnaCare',
    page_icon=str(Path(__file__).with_name('assets') / 'apnacare_icon.png'),
    layout='centered',
    initial_sidebar_state='collapsed'
)

FILE = Path(__file__).with_name('apnacare_data.json')
DB = FILE.with_suffix('.sqlite3')

def connect():
    c = sqlite3.connect(DB)
    c.execute('CREATE TABLE IF NOT EXISTS care (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
    return c

DEFAULT = {
    'tasks': [],
    'alerts': [],
    'notes': [],
    'phone': '',
    'name': 'Friend',
    'profile': {},
    'medicines': [],
    'contacts': [],
    'routines': [],
    'family': [],
    'hospital': {},
    'sos_log': [],
    'sos_delay': 10
}

def load():
    with connect() as c:
        row = c.execute('SELECT payload FROM care WHERE id=1').fetchone()
    if row:
        return {**json.loads(json.dumps(DEFAULT)), **json.loads(row[0])}
    if FILE.exists():
        return {**json.loads(json.dumps(DEFAULT)), **json.loads(FILE.read_text(encoding='utf-8'))}
    return json.loads(json.dumps(DEFAULT))

def save():
    with connect() as c:
        c.execute('INSERT OR REPLACE INTO care VALUES (1,?)', (json.dumps(d, ensure_ascii=False),))

def uid():
    return uuid.uuid4().hex

def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M')

def alert(message):
    d['alerts'].insert(0, {'id': uid(), 'message': message, 'at': now(), 'ack': False})
    save()

def load_demo_data():
    today_str = str(date.today())
    d['name'] = 'Asha Devi'
    d['phone'] = '+919876543210'
    d['profile'] = {
        'age': 72,
        'conditions': 'Type 2 Diabetes, Mild Hypertension',
        'allergies': 'Penicillin',
        'instructions': 'Take morning BP tablet with water after breakfast. Light 15-min evening walk.'
    }
    if not d['routines']:
        d['routines'] = [
            {'id': uid(), 'name': 'Morning Blood Pressure Tablet', 'category': 'Medicine', 'time': '08:30'},
            {'id': uid(), 'name': 'Breakfast', 'category': 'Meal', 'time': '08:00'},
            {'id': uid(), 'name': 'Lunch', 'category': 'Meal', 'time': '13:00'},
            {'id': uid(), 'name': 'Drink a glass of water', 'category': 'Water', 'time': '11:00'},
            {'id': uid(), 'name': 'Evening Walk', 'category': 'Walk', 'time': '17:30'},
        ]
    if not d['tasks']:
        d['tasks'] = [
            {'id': uid(), 'name': 'Morning Blood Pressure Tablet', 'category': 'Medicine', 'date': today_str, 'time': '08:30', 'owner': 'Self', 'done': False},
            {'id': uid(), 'name': 'Cardiology Follow-up Call', 'category': 'Doctor visit', 'date': today_str, 'time': '16:00', 'owner': 'Son (Rohan)', 'done': False},
            {'id': uid(), 'name': 'Drink a glass of water', 'category': 'Water', 'date': today_str, 'time': '11:00', 'owner': 'Self', 'done': True},
        ]
    if not d['medicines']:
        d['medicines'] = [
            {'id': uid(), 'name': 'Amlodipine 5mg', 'instructions': '1 tablet after breakfast daily', 'doctor': 'Dr. Meera Kulkarni'},
            {'id': uid(), 'name': 'Metformin 500mg', 'instructions': '1 tablet after dinner daily', 'doctor': 'Dr. Rajesh Deshmukh'},
        ]
    if not d['contacts']:
        d['contacts'] = [
            {'id': uid(), 'name': 'Dr. Meera Kulkarni (Cardiologist)', 'phone': '+917122223344', 'details': 'Care Clinic, Dharampeth'},
            {'id': uid(), 'name': 'Rohan (Son)', 'phone': '+919876543210', 'details': 'Primary Family Caregiver'},
        ]
    if not d['alerts']:
        d['alerts'] = [
            {'id': uid(), 'message': 'Daily check-in: I am feeling well today.', 'at': now(), 'ack': False}
        ]
    if not d['notes']:
        d['notes'] = [
            {'id': uid(), 'who': 'Rohan', 'note': 'Refilled BP tablets for the next 30 days. Kept on dining table.', 'at': now(), 'ack': False}
        ]
    if not d.get('hospital', {}).get('phone'):
        d['hospital'] = {'name': 'City Care Hospital (demo)', 'phone': '+917122223355'}
    if not d.get('family'):
        d['family'] = [{'name': 'Priya (Daughter)', 'phone': '+919876500001'}]
    save()

d = load()

# Materialize today's recurring reminders once
changed = False
for r in d['routines']:
    if not any(t.get('routine_id') == r['id'] and t['date'] == str(date.today()) for t in d['tasks']):
        d['tasks'].append(dict(
            id=uid(), name=r['name'], category=r['category'],
            date=str(date.today()), time=r['time'],
            owner='Family', done=False, routine_id=r['id']
        ))
        changed = True
if changed:
    save()

PAGES = ['🏠 Home', '🎙️ Talk', '💊 Reminders', '🩺 Health', '🏥 Doctors', '🚨 SOS', '👪 Family', '⚙️ Settings']
if 'active_page' not in st.session_state:
    st.session_state['active_page'] = '🏠 Home'

def go_to(target):
    st.session_state['active_page'] = target

# ---------------- MOBILE-FIRST, ELDER-FRIENDLY CSS ---------------- #
st.markdown("""<style>
:root {
  --cc-primary: #066f64;
  --cc-primary-light: #e2f5ef;
  --cc-deep: #044e47;
  --cc-bg: #f4f9f8;
  --cc-ink: #102a2e;
  --cc-muted: #4a666a;
  --cc-border: #c5ded9;
  --cc-danger: #d32f2f;
  --cc-danger-dark: #9a0007;
  --cc-ok: #1f8b4c;
}

#MainMenu, footer, header { visibility: hidden; }

.stApp {
  background: var(--cc-bg);
  color: var(--cc-ink);
}

.block-container {
  max-width: 480px !important;
  margin: 0 auto !important;
  padding: 0.75rem 0.9rem 2.8rem !important;
}

h1, h2, h3, p, label, [data-testid="stMarkdownContainer"] {
  color: var(--cc-ink);
}
h1 {
  font-size: 1.85rem !important;
  font-weight: 850 !important;
  letter-spacing: -0.02em;
  margin-bottom: 0.1rem !important;
  padding-top: 0 !important;
}
h2 {
  font-size: 1.35rem !important;
  font-weight: 800 !important;
  margin-top: 0.4rem !important;
}
.stCaption, [data-testid="stCaptionContainer"] {
  color: var(--cc-muted) !important;
  font-size: 0.94rem !important;
  margin-bottom: 0.6rem !important;
}

.hero {
  background: linear-gradient(135deg, #066f64, #044e47);
  color: #ffffff;
  padding: 18px 20px;
  border-radius: 20px;
  font-size: 1rem;
  margin: 10px 0 12px;
  box-shadow: 0 8px 20px rgba(4, 78, 71, 0.18);
}
.hero strong {
  font-size: 1.55rem;
  color: #ffffff;
  line-height: 1.2;
  display: block;
  margin-bottom: 4px;
}

.voicehero {
  text-align: center;
  padding: 16px 14px;
  background: linear-gradient(180deg, #dff3ec, #f2faf7);
  border: 2px solid #a8d5c9;
  border-radius: 20px;
  margin: 10px 0 12px;
}
.voicehero h2 {
  color: #044e47 !important;
  font-size: 1.35rem !important;
  margin: 0 0 4px 0 !important;
}
.voicehero p {
  font-size: 0.98rem;
  color: #2c5450 !important;
  margin: 0;
}

[data-testid="stHorizontalBlock"] {
  gap: 8px !important;
}
[data-testid="column"] {
  padding: 0 !important;
}

.stButton button, .stFormSubmitButton button, .stLinkButton a {
  min-height: 48px !important;
  width: 100% !important;
  border-radius: 14px !important;
  font-size: 0.92rem !important;
  font-weight: 700 !important;
  padding: 8px 8px !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
  transition: transform .1s ease, box-shadow .1s ease;
  border: 1.5px solid var(--cc-border) !important;
}
.stButton button[kind="primary"], .stFormSubmitButton button {
  background: var(--cc-primary) !important;
  color: #ffffff !important;
  border-color: var(--cc-primary) !important;
}
.stButton button[kind="primary"] p, .stFormSubmitButton button p {
  color: #ffffff !important;
  font-weight: 700 !important;
  margin: 0 !important;
}
.stButton button[kind="secondary"] {
  background: #ffffff !important;
  color: var(--cc-ink) !important;
  border-color: var(--cc-border) !important;
}
.stButton button[kind="secondary"] p {
  color: var(--cc-ink) !important;
  font-weight: 650 !important;
  margin: 0 !important;
}
.stLinkButton a {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  background: #e1f2ed !important;
  color: #044e47 !important;
  border: 1.5px solid #8fc4b7 !important;
  text-decoration: none !important;
}

.big-action .stButton button {
  min-height: 54px !important;
  font-size: 1rem !important;
  border-radius: 16px !important;
}

.btn-green .stButton button {
  background: var(--cc-ok) !important;
  border-color: var(--cc-ok) !important;
  color: #ffffff !important;
}
.btn-green .stButton button p { color: #ffffff !important; }
.btn-red .stButton button {
  background: var(--cc-danger) !important;
  border-color: var(--cc-danger) !important;
  color: #ffffff !important;
}
.btn-red .stButton button p { color: #ffffff !important; }

[data-testid="stAudioInput"] {
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  max-width: 100% !important;
  margin: 4px auto 12px !important;
  text-align: center !important;
}
[data-testid="stAudioInput"] label {
  text-align: center !important;
  width: 100% !important;
  font-size: 0.95rem !important;
  color: var(--cc-muted) !important;
  margin-bottom: 6px !important;
}
[data-testid="stAudioInput"] > div {
  width: 100% !important;
  max-width: 360px !important;
  border-radius: 999px !important;
  background: #ffffff !important;
  border: 2px solid #9fd0c3 !important;
  padding: 6px 12px !important;
  box-shadow: 0 6px 18px rgba(6, 111, 100, 0.14) !important;
}
[data-testid="stAudioInput"] button {
  border-radius: 50% !important;
  background: var(--cc-primary) !important;
  color: #ffffff !important;
}

[data-testid="stMetric"] {
  background: #ffffff;
  border: 1.5px solid var(--cc-border);
  border-radius: 16px;
  padding: 12px;
  text-align: center;
}
[data-testid="stMetricLabel"] { justify-content: center !important; }
[data-testid="stMetricValue"] {
  font-size: 1.65rem !important;
  color: #044e47 !important;
  font-weight: 850 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #ffffff;
  border: 1.5px solid var(--cc-border);
  border-radius: 18px;
  padding: 10px 12px;
  margin-bottom: 10px;
}
[data-testid="stForm"] {
  background: #ffffff;
  border: 1.5px solid var(--cc-border);
  border-radius: 18px;
  padding: 16px;
}
input, textarea, [data-baseweb="select"] {
  font-size: 16px !important;
  border-radius: 12px !important;
}

.sos-banner {
  background: #ffebee;
  border: 2.5px solid var(--cc-danger);
  border-radius: 18px;
  padding: 18px;
  text-align: center;
  margin-bottom: 14px;
}
.sos-banner h3 { color: var(--cc-danger-dark) !important; margin: 0 0 6px 0; }
.sos-banner p { color: #5f0000 !important; margin: 0; font-size: 1rem; }
.task-badge-due { color: #b71c1c; font-weight: 800; }
.task-badge-done { color: #1b5e20; font-weight: 800; }
.task-badge-pending { color: #066f64; font-weight: 800; }

@media (max-width: 640px) {
  .block-container { padding: 0.6rem 0.65rem 2.2rem !important; }
  [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
  .stButton button {
    font-size: 0.8rem !important;
    padding: 6px 4px !important;
    min-height: 44px !important;
  }
}
</style>""", unsafe_allow_html=True)


# ---------------- SOS + WAKE WORD ---------------- #
LANG_MAP = {'English (India)': 'en-IN', 'Hindi': 'hi-IN', 'Marathi': 'mr-IN'}
CANCEL_WORDS = ('cancel', 'stop', 'i am okay', 'i am ok', 'i am fine', 'i am safe', "i'm okay", "i'm fine", "i'm safe", 'false alarm')
WAKE_HTML = (Path(__file__).with_name('wake_component') / 'index.html').read_text(encoding='utf-8')

def start_sos(reason):
    """Begin the cancellable countdown. Used for voice triggers so a false alarm can be stopped."""
    if not st.session_state.get('sos_pending'):
        st.session_state['sos_pending'] = {'deadline': _time.time() + d.get('sos_delay', 10), 'reason': reason}

def fire_sos(reason):
    """Send the SOS now: log it, alert the family dashboard, prepare/send messages."""
    st.session_state['sos_pending'] = None
    loc = st.session_state.get('loc')
    event = sos.dispatch(d, loc, reason, now(), uid())
    d['sos_log'].insert(0, event)
    del d['sos_log'][20:]
    alert('🚨 SOS: ' + reason + (' • Location: ' + sos.map_link(loc) if loc else ''))
    st.session_state['sos_event'] = event
    st.session_state.update(voice_action=None, voice_mode='SOS sent', heard=reason, voice_nonce=uid(),
                            voice_answer='SOS sent to your family and the hospital. Help is on the way. Stay calm and stay where you are.')

def process_query(q, source='text'):
    """One entry point for typed, mic and wake-word requests."""
    st.session_state['source_url'] = None
    if st.session_state.get('sos_pending') and any(w in q.casefold() for w in CANCEL_WORDS):
        st.session_state['sos_pending'] = None
        st.session_state.update(voice_action=None, voice_mode='SOS cancelled', heard=q, voice_nonce=uid(),
                                voice_answer='Okay, I cancelled the SOS. I am glad you are safe.')
        return
    result = route(q, d, now())
    if result:
        ans, action = result
        mode = 'Voice command'
    else:
        ans, mode = answer(q, d['profile'], d['tasks'], st.session_state.get('api_key', ''), st.session_state.get('share_profile', False))
        action = {'kind': 'sos', 'reason': 'Urgent symptoms: ' + q[:60]} if mode == 'Urgent guidance' else None
    if action and action.get('kind') == 'sos' and source in ('mic', 'wake'):
        start_sos(action.get('reason', 'SOS requested by voice'))
        action = None
    st.session_state.update(voice_action=action, voice_answer=ans, voice_mode=mode, heard=q, voice_nonce=uid())

@st.fragment(run_every=1)
def sos_countdown():
    p = st.session_state.get('sos_pending')
    if not p:
        return
    left = int(round(p['deadline'] - _time.time()))
    if left <= 0:
        fire_sos(p['reason'])
        st.rerun()
    st.markdown(
        f'<div class="sos-banner"><h3>🚨 Sending SOS in {left}s</h3>'
        '<p>Your family and the hospital will be alerted. Say <b>cancel</b> or tap the green button if you are safe.</p></div>',
        unsafe_allow_html=True)
    a, b = st.columns(2)
    if a.button('✅ I am safe', key='sos_cancel', type='primary', use_container_width=True):
        st.session_state['sos_pending'] = None
        st.rerun()
    if b.button('🚨 Send now', key='sos_now', use_container_width=True):
        fire_sos(p['reason'])
        st.rerun()

def sos_panel(ev):
    loc = tuple(ev['loc']) if ev.get('loc') else None
    st.markdown(
        f'<div class="sos-banner"><h3>🚨 SOS raised at {ev["at"]}</h3>'
        f'<p>{"Messages were sent automatically." if ev.get("auto") else "Family dashboard alerted. Tap below to send each message and call."}</p></div>',
        unsafe_allow_html=True)
    if not ev['results']:
        st.warning('No family or hospital phone saved yet. Add them in ⚙️ Settings. Use the emergency buttons below.')
    for r in ev['results']:
        with st.container(border=True):
            icon = '🏥' if r['role'] == 'Hospital' else '👪'
            st.markdown(f"**{icon} {r['name']}**  •  {r['phone']}")
            st.caption('✅ SMS sent automatically' if r['status'] == 'sent' else
                       ('⚠️ Auto-send ' + r['status'] if r['status'].startswith('failed') else '📲 Message ready: tap to send'))
            c1, c2, c3 = st.columns(3)
            c1.link_button('📞 Call', 'tel:' + r['phone'], use_container_width=True)
            c2.link_button('💬 SMS', sos.sms_link(r['phone'], r['body']), use_container_width=True)
            c3.link_button('🟢 WhatsApp', sos.wa_link(r['phone'], r['body']), use_container_width=True)
    e1, e2 = st.columns(2)
    e1.link_button('📞 112 Emergency', 'tel:' + sos.EMERGENCY, use_container_width=True)
    e2.link_button('🚑 108 Ambulance', 'tel:' + sos.AMBULANCE, use_container_width=True)
    st.link_button('🗺️ Nearest hospital on Maps', sos.hospital_link(loc), use_container_width=True)
    if not loc:
        st.caption('📍 Location was not shared. Turn on hands-free listening and allow location so family can see where you are.')
    if st.button('Dismiss SOS panel', key='sos_dismiss', use_container_width=True):
        st.session_state['sos_event'] = None
        st.rerun()

# Logo is embedded as base64 HTML (st.image would import NumPy, which some locked-down PCs block)
import base64 as _b64
_logo = Path(__file__).with_name('assets') / 'apnacare_logo.png'
if _logo.exists():
    st.markdown(f'<img src="data:image/png;base64,{_b64.b64encode(_logo.read_bytes()).decode()}" style="width:230px;max-width:70%;margin:2px 0 6px;" alt="ApnaCare">', unsafe_allow_html=True)
else:
    st.title('ApnaCare')
st.caption(f"Hello, {d.get('name', 'Friend')} • Say “Hey ApnaCare” for hands-free help")

nav_cols = st.columns(4)
for i, target in enumerate(PAGES[:4]):
    btn_type = "primary" if st.session_state['active_page'] == target else "secondary"
    if nav_cols[i].button(target, key=f'nav_top_{i}', type=btn_type, use_container_width=True):
        go_to(target)
        st.rerun()

nav_cols2 = st.columns(4)
for i, target in enumerate(PAGES[4:]):
    btn_type = "primary" if st.session_state['active_page'] == target else "secondary"
    if nav_cols2[i].button(target, key=f'nav_bot_{i}', type=btn_type, use_container_width=True):
        go_to(target)
        st.rerun()

page = st.session_state['active_page']

# Hands-free wake word ("Hey ApnaCare"): runs in the browser, only wake-word requests reach the app.
_locale = LANG_MAP.get(st.session_state.get('voice_language', 'English (India)'), 'en-IN')
components.html(WAKE_HTML.replace('__LANG__', _locale), height=76)
st.markdown('<style>div[data-testid="stTextInput"]:has(input[aria-label="wake_bridge"]){position:absolute!important;left:-9999px!important;height:1px!important;overflow:hidden!important}</style>', unsafe_allow_html=True)
_raw = st.text_input('wake_bridge', key='wake_bridge', label_visibility='collapsed')
try:
    _evt = json.loads(_raw) if _raw else None
except Exception:
    _evt = None
if _evt and _evt.get('id') != st.session_state.get('wake_last_id'):
    st.session_state['wake_last_id'] = _evt['id']
    if _evt.get('lat') is not None:
        st.session_state['loc'] = (_evt['lat'], _evt['lon'])
    _text = (_evt.get('text') or '').strip()
    if _text:
        process_query(_text, source='wake')
        go_to('🎙️ Talk')
        st.rerun()

if st.session_state.get('sos_pending'):
    sos_countdown()
if st.session_state.get('sos_event'):
    sos_panel(st.session_state['sos_event'])

pending = [t for t in d['tasks'] if not t['done']]
due = [t for t in pending if (t['date'] + ' ' + t['time']) <= now()]
if due and page != '💊 Reminders':
    st.warning(f"🔔 **{len(due)}** reminder(s) due right now. Tap **💊 Reminders**.")

def show_tasks(tasks, key_prefix='t'):
    for t in tasks:
        is_due = (not t['done']) and ((t['date'] + ' ' + t['time']) <= now())
        with st.container(border=True):
            status_html = (
                '<span class="task-badge-done">✅ Done</span>' if t['done']
                else ('<span class="task-badge-due">🔔 Due Now</span>' if is_due
                      else '<span class="task-badge-pending">⏳ Upcoming</span>')
            )
            st.markdown(f"**{t['category']} — {t['name']}**  •  {status_html}", unsafe_allow_html=True)
            st.caption(f"📅 {t['date']}  |  ⏰ {t['time']}  |  👤 {t.get('owner', 'Family')}")
            a, b = st.columns(2)
            if not t['done']:
                if a.button('✓ Done', key=f'{key_prefix}_done_{t["id"]}', type="primary", use_container_width=True):
                    t['done'] = True
                    save()
                    st.rerun()
            else:
                if a.button('↩ Undo', key=f'{key_prefix}_undo_{t["id"]}', use_container_width=True):
                    t['done'] = False
                    save()
                    st.rerun()
            label = 'Skip' if t.get('routine_id') else 'Delete'
            if b.button(label, key=f'{key_prefix}_del_{t["id"]}', use_container_width=True):
                if t.get('routine_id'):
                    t['done'] = True
                else:
                    d['tasks'].remove(t)
                save()
                st.rerun()

def voice_panel():
    st.markdown(
        '<div class="voicehero"><h2>🎙️ Tap to Talk</h2>'
        '<p>Ask anything, set a reminder, or call your family.</p></div>',
        unsafe_allow_html=True
    )
    audio = st.audio_input('Tap the mic button to speak, then tap again to stop.', key='main_mic')

    def respond(q, source='text'):
        process_query(q, source)

    if audio:
        raw = audio.getvalue()
        fingerprint = hashlib.sha256(raw).hexdigest()
        if fingerprint != st.session_state.get('last_recording'):
            st.session_state['last_recording'] = fingerprint
            try:
                import speech_recognition as sr
                lang_map = LANG_MAP
                locale = lang_map.get(st.session_state.get('voice_language', 'English (India)'), 'en-IN')
                with st.spinner('Listening…'):
                    r = sr.Recognizer()
                    with sr.AudioFile(io.BytesIO(raw)) as source:
                        recording = r.record(source)
                    q = r.recognize_google(recording, language=locale)
                    respond(q, 'mic')
            except Exception:
                st.warning('Could not hear clearly. Please try again or type below.')

    with st.form('voice_text_form', clear_on_submit=True):
        q = st.text_input('Type your question here', placeholder='e.g. What are my reminders?', label_visibility='collapsed')
        if st.form_submit_button('Ask ApnaCare', use_container_width=True) and q.strip():
            with st.spinner('Preparing answer…'):
                respond(q.strip())

    qcols = st.columns(3)
    if qcols[0].button('Reminders?', key='chip_rem', use_container_width=True):
        respond('What are my reminders?')
        st.rerun()
    if qcols[1].button('Cardiologist', key='chip_doc', use_container_width=True):
        respond('Find a cardiologist')
        st.rerun()
    if qcols[2].button('Call Family', key='chip_fam', use_container_width=True):
        respond('Call family')
        st.rerun()

    with st.expander('Voice language & AI options'):
        st.selectbox('Language', ['English (India)', 'Hindi', 'Marathi'], key='voice_language')
        st.checkbox('Read answers aloud automatically', value=True, key='auto_speak')
        st.checkbox('Share my health profile with live AI', value=False, key='share_profile')

    if st.session_state.get('voice_answer'):
        lang_map = {'English (India)': 'en-IN', 'Hindi': 'hi-IN', 'Marathi': 'mr-IN'}
        locale = lang_map.get(st.session_state.get('voice_language', 'English (India)'), 'en-IN')
        auto = st.session_state.get('auto_speak', True)
        with st.container(border=True):
            st.markdown(f"**You said:** {st.session_state['heard']}")
            st.caption(st.session_state['voice_mode'])
            st.info(st.session_state['voice_answer'])
            spoken = json.dumps(st.session_state['voice_answer']).replace('<', '\u003c')
            nonce = json.dumps(st.session_state['voice_nonce'])
            lang = json.dumps(locale)
            autoplay = 'true' if auto else 'false'
            components.html(f"""
              <div style="display:flex;gap:8px;align-items:center;">
                <button style="flex:1;font-size:16px;font-weight:700;padding:10px 12px;border-radius:12px;border:none;background:#066f64;color:white;cursor:pointer;" onclick="speak()">🔊 Hear Answer</button>
                <button style="font-size:16px;font-weight:700;padding:10px 16px;border-radius:12px;border:2px solid #066f64;background:white;color:#066f64;cursor:pointer;" onclick="speechSynthesis.cancel()">⏹ Stop</button>
              </div>
              <script>
                const text={spoken}, nonce={nonce};
                function speak(){{
                  if(window.speechSynthesis){{
                    speechSynthesis.cancel();
                    const u=new SpeechSynthesisUtterance(text);
                    u.lang={lang}; u.rate=0.88;
                    window.speechSynthesis.speak(u);
                  }}
                }}
                if({autoplay}){{
                  try {{
                    if(sessionStorage.getItem('cc-spoken')!==nonce){{
                      sessionStorage.setItem('cc-spoken',nonce); speak();
                    }}
                  }} catch(e) {{ speak(); }}
                }}
              </script>
            """, height=58)

            action = st.session_state.get('voice_action')
            if action:
                kind = action['kind']
                if kind == 'doctor':
                    st.link_button('🗺️ Open Google Maps for Doctors', 'https://www.google.com/maps/search/?api=1&query=' + quote(action['query']))
                elif kind == 'call':
                    st.link_button('📞 Call Emergency (112)', 'tel:112')
                    if d['phone']:
                        st.link_button('📞 Call Family Now', 'tel:' + d['phone'])
                    if st.button('🚨 Alert family & hospital now', key='voice_sos_confirm', type="primary"):
                        fire_sos('SOS requested from the Talk screen')
                        st.rerun()
                elif kind == 'sos':
                    if st.button('🚨 Alert family & hospital now', key='voice_sos_typed', type="primary"):
                        fire_sos(action.get('reason', 'SOS requested'))
                        st.rerun()
                elif kind == 'family':
                    if d['phone']:
                        st.link_button('📞 Call Family', 'tel:' + d['phone'])
                    if st.button('✅ Confirm: I am Okay', key='voice_fam_confirm', type="primary"):
                        alert('Voice check-in: I am okay.')
                        st.session_state['voice_action'] = None
                        st.success('Check-in saved for your family!')
                        st.rerun()
                elif kind == 'reminder':
                    with st.form('voice_reminder'):
                        name = st.text_input('Confirm reminder', value=action['name'])
                        day = st.date_input('Date', date.today())
                        clock = st.time_input('Time', time(9, 0))
                        daily = st.checkbox('Repeat every day')
                        if st.form_submit_button('Save Confirmed Reminder') and name.strip():
                            if daily:
                                d['routines'].append(dict(id=uid(), name=name, category='Other', time=clock.strftime('%H:%M')))
                            else:
                                d['tasks'].append(dict(id=uid(), name=name, category='Other', date=str(day), time=clock.strftime('%H:%M'), owner='Family', done=False))
                            save()
                            st.session_state['voice_action'] = None
                            st.session_state['voice_answer'] = 'Your reminder has been saved.'
                            st.session_state['voice_nonce'] = uid()
                            st.rerun()

if page in ('🏠 Home', '🎙️ Talk'):
    st.markdown('<div class="hero"><strong>Your Voice. Your Care.</strong>Everything you need for a safe, calm day.</div>', unsafe_allow_html=True)

    if not d['tasks'] and not d['medicines'] and not d['contacts']:
        st.markdown('<div class="big-action">', unsafe_allow_html=True)
        if st.button('✨ Load Full Demo Data (Hackathon Showcase)', key='home_demo_load', type="primary", use_container_width=True):
            load_demo_data()
            st.success('Demo profile, reminders, medicines & contacts loaded!')
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    voice_panel()

    if page == '🏠 Home':
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="btn-green">', unsafe_allow_html=True)
            if st.button('💚 I am Okay', key='home_checkin', use_container_width=True):
                alert('Daily check-in: I am okay.')
                st.success('Check-in sent to your Family Dashboard!')
            st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="btn-red">', unsafe_allow_html=True)
            if st.button('🚨 Emergency SOS', key='home_sos_btn', use_container_width=True):
                go_to('🚨 SOS')
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        m1.metric('Pending', len(pending))
        m2.metric('Done', len(d['tasks']) - len(pending))
        m3.metric('Alerts', sum(not x['ack'] for x in d['alerts']))

        st.subheader('Your Next Reminders')
        if pending:
            show_tasks(sorted(pending, key=lambda t: t['date'] + t['time'])[:3], key_prefix='home')
        else:
            st.info('All done for now! Tap **💊 Reminders** to add a new task.')

elif page == '💊 Reminders':
    st.header('💊 My Reminders')
    with st.expander('➕ Add a One-Time Reminder', expanded=True):
        with st.form('new_task', clear_on_submit=True):
            name = st.text_input('What should I remind you about?')
            cat = st.selectbox('Type', ['Medicine', 'Doctor visit', 'Water', 'Meal', 'Walk', 'Other'])
            a, b = st.columns(2)
            day = a.date_input('Date', date.today())
            clock = b.time_input('Time', time(9, 0))
            owner = st.text_input('Caregiver responsible (optional)', value='Self')
            if st.form_submit_button('Save Reminder', use_container_width=True):
                if name.strip():
                    d['tasks'].append({
                        'id': uid(), 'name': name.strip(), 'category': cat,
                        'date': str(day), 'time': clock.strftime('%H:%M'),
                        'owner': owner.strip() or 'Self', 'done': False
                    })
                    save()
                    st.success('Reminder saved!')
                    st.rerun()
                else:
                    st.warning('Please enter a reminder name.')

    with st.expander('🔁 Daily Repeating Routines', expanded=False):
        if st.button('Add Standard Daily Routine', type="primary", use_container_width=True):
            for name, cat, clock in [
                ('Breakfast', 'Meal', '08:00'),
                ('Lunch', 'Meal', '13:00'),
                ('Dinner', 'Meal', '19:00'),
                ('Drink Water', 'Water', '10:30')
            ]:
                if not any(r['name'] == name for r in d['routines']):
                    d['routines'].append(dict(id=uid(), name=name, category=cat, time=clock))
            save()
            st.rerun()
        with st.form('routine_form', clear_on_submit=True):
            rn = st.text_input('Daily activity or medicine')
            rc = st.selectbox('Category', ['Meal', 'Water', 'Medicine', 'Walk', 'Other'])
            rt = st.time_input('Every day at', time(8, 0))
            if st.form_submit_button('Add Daily Activity', use_container_width=True):
                if rn.strip():
                    d['routines'].append(dict(id=uid(), name=rn.strip(), category=rc, time=rt.strftime('%H:%M')))
                    save()
                    st.rerun()
        for r in d['routines']:
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**{r['time']}** — {r['category']}: {r['name']}")
            if c2.button('Del', key='r_' + r['id'], use_container_width=True):
                d['routines'].remove(r)
                d['tasks'] = [t for t in d['tasks'] if t.get('routine_id') != r['id'] or t['done']]
                save()
                st.rerun()

    st.subheader('All Reminders')
    if d['tasks']:
        show_tasks(sorted(d['tasks'], key=lambda t: (t['done'], t['date'], t['time'])), key_prefix='rem')
    else:
        st.info('No reminders yet. Add one above!')

elif page == '🩺 Health':
    st.header('🩺 Health & Medicines')
    st.caption('Use fictional data for hackathon demos.')
    p = d['profile']
    with st.form('profile_form'):
        age = st.number_input('Age', min_value=0, max_value=120, value=int(p.get('age', 70)))
        conditions = st.text_area('Known health conditions', p.get('conditions', ''))
        allergies = st.text_area('Allergies', p.get('allergies', ''))
        instructions = st.text_area('Doctor instructions', p.get('instructions', ''))
        if st.form_submit_button('Save Health Profile', use_container_width=True):
            d['profile'] = dict(age=age, conditions=conditions, allergies=allergies, instructions=instructions)
            save()
            st.success('Health profile saved!')

    st.subheader('💊 Prescribed Medicines')
    with st.form('medicine_form', clear_on_submit=True):
        mn = st.text_input('Medicine name')
        mi = st.text_area('Exact instructions from doctor')
        md = st.text_input('Prescribing doctor')
        mt = st.time_input('Reminder time', time(9, 0))
        daily = st.checkbox('Also add a daily reminder')
        if st.form_submit_button('Save Medicine', use_container_width=True):
            if mn.strip() and mi.strip() and md.strip():
                d['medicines'].append(dict(id=uid(), name=mn.strip(), instructions=mi.strip(), doctor=md.strip()))
                if daily:
                    d['routines'].append(dict(id=uid(), name=mn.strip() + ' (follow prescription)', category='Medicine', time=mt.strftime('%H:%M')))
                save()
                st.success('Medicine saved!')
                st.rerun()
            else:
                st.warning('Please enter medicine name, instructions, and doctor.')

    for m in d['medicines']:
        with st.container(border=True):
            st.markdown(f"**{m['name']}**")
            st.write(m['instructions'])
            st.caption(f"Prescribed by {m['doctor']}")
            if st.button('Remove', key='m_' + m['id'], use_container_width=True):
                d['medicines'].remove(m)
                save()
                st.rerun()

elif page == '🏥 Doctors':
    st.header('🏥 Find a Doctor')
    city = st.text_input('Your city or locality', value='Nagpur, India')
    specialty = st.selectbox('Specialization', [
        'General physician', 'Geriatrician', 'Cardiologist', 'Diabetologist',
        'Orthopedic doctor', 'Ophthalmologist', 'Neurologist', 'Dentist', 'Hospital'
    ])
    st.link_button(
        f'🗺️ Find {specialty} Near Me',
        'https://www.google.com/maps/search/?api=1&query=' + quote(specialty + ' near ' + city),
        use_container_width=True
    )

    st.subheader('Saved Contacts')
    with st.form('doctor_form', clear_on_submit=True):
        dn = st.text_input('Doctor or clinic name')
        dp = st.text_input('Phone number')
        ds = st.text_input('Specialization / address')
        if st.form_submit_button('Save Contact', use_container_width=True):
            clean = dp.replace(' ', '').replace('-', '')
            if dn.strip() and clean.lstrip('+').isdigit() and 7 <= len(clean.lstrip('+')) <= 15:
                d['contacts'].append(dict(id=uid(), name=dn.strip(), phone=clean, details=ds.strip()))
                save()
                st.success('Contact saved!')
                st.rerun()
            else:
                st.warning('Enter a valid name and phone number.')

    for c in d['contacts']:
        with st.container(border=True):
            st.markdown(f"**{c['name']}**")
            st.write(c['details'])
            st.caption(f"📞 {c['phone']}")
            a, b = st.columns(2)
            a.link_button('📞 Call', 'tel:' + c['phone'], use_container_width=True)
            if b.button('Remove', key='c_' + c['id'], use_container_width=True):
                d['contacts'].remove(c)
                save()
                st.rerun()

elif page == '🚨 SOS':
    if not st.session_state.get('sos_event') and not st.session_state.get('sos_pending'):
        st.markdown("""<div class="sos-banner">
          <h3>🚨 Emergency Help</h3>
          <p>One tap alerts your family and the hospital. Or say <strong>“Hey ApnaCare, help me”</strong>.</p>
        </div>""", unsafe_allow_html=True)
        st.markdown('<div class="btn-red big-action">', unsafe_allow_html=True)
        if st.button('🚨 SEND SOS TO FAMILY & HOSPITAL', key='sos_big', use_container_width=True):
            fire_sos('SOS button pressed')
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        q1, q2 = st.columns(2)
        q1.link_button('📞 CALL 112 (Emergency)', 'tel:112', use_container_width=True)
        q2.link_button('🚑 CALL 108 (Ambulance)', 'tel:108', use_container_width=True)
        st.link_button('🗺️ Find Nearest Hospital', sos.hospital_link(st.session_state.get('loc')), use_container_width=True)

    st.subheader('Who gets alerted')
    people = sos.recipients(d)
    if people:
        for r in people:
            st.write(('🏥 ' if r['role'] == 'Hospital' else '👪 ') + f"**{r['name']}** — {r['phone']}")
    else:
        st.info('Add family and hospital numbers in **⚙️ Settings** first.')
    st.caption('Auto-send SMS: ' + ('ON (Twilio)' if sos.twilio_configured() else 'OFF. Tap-to-send links are used instead.'))
    if d['sos_log']:
        with st.expander('Recent SOS alerts'):
            for ev in d['sos_log'][:5]:
                st.write(f"{ev['at']} — {ev['reason']}")

elif page == '👪 Family':
    st.header('👪 Family Dashboard')
    if st.button('🔄 Refresh Dashboard', type="primary", use_container_width=True):
        st.rerun()

    st.subheader('Notifications & Alerts')
    for x in d['alerts']:
        with st.container(border=True):
            st.markdown(f"**{x['message']}**")
            st.caption(f"{x['at']}  •  {'✅ Acknowledged' if x['ack'] else '🔔 New'}")
            if not x['ack'] and st.button('Acknowledge', key='ack_' + x['id'], type="primary", use_container_width=True):
                x['ack'] = True
                save()
                st.rerun()
    if not d['alerts']:
        st.info('No alerts yet.')

    st.subheader('Caregiver Handover')
    with st.form('handover_form', clear_on_submit=True):
        who = st.text_input('Your name')
        note = st.text_area('What was done or needs attention?')
        if st.form_submit_button('Save Handover Note', use_container_width=True):
            if who.strip() and note.strip():
                d['notes'].insert(0, {'id': uid(), 'who': who.strip(), 'note': note.strip(), 'at': now(), 'ack': False})
                save()
                st.rerun()
            else:
                st.warning('Enter both your name and note.')

    for n in d['notes']:
        with st.container(border=True):
            st.markdown(f"**{n['who']}** • {n['at']}")
            st.write(n['note'])
            st.caption('✅ Acknowledged' if n['ack'] else '⏳ Awaiting acknowledgement')
            if not n['ack'] and st.button('Accept Handover', key='note_' + n['id'], type="primary", use_container_width=True):
                n['ack'] = True
                save()
                st.rerun()

    st.subheader('All Care Tasks')
    show_tasks(d['tasks'], key_prefix='fam')

else:  # ⚙️ Settings
    st.header('⚙️ Settings')
    st.text_input(
        'Optional OpenAI API key (session only)',
        type='password',
        key='api_key_widget',
        value=st.session_state.get('api_key', ''),
        on_change=lambda: st.session_state.update(api_key=st.session_state.api_key_widget)
    )
    st.caption('Without an API key, ApnaCare runs in offline guidance mode.')

    with st.form('settings_form'):
        uname = st.text_input('Your name (elder)', value=d.get('name', 'Friend'))
        phone = st.text_input('Family phone number', value=d['phone'])
        fam2 = (d.get('family') or [{}])[0]
        f2n = st.text_input('Second family contact name', value=fam2.get('name', ''))
        f2p = st.text_input('Second family contact phone', value=fam2.get('phone', ''))
        hosp = d.get('hospital') or {}
        hn = st.text_input('Hospital / clinic name', value=hosp.get('name', ''))
        hp = st.text_input('Hospital phone number', value=hosp.get('phone', ''))
        delay = st.slider('SOS countdown for voice triggers (seconds)', 5, 30, int(d.get('sos_delay', 10)))
        if st.form_submit_button('Save Settings', use_container_width=True):
            nums = [sos.norm_phone(x) for x in (phone, f2p, hp)]
            if all(not n or sos.valid_phone(n) for n in nums):
                d['name'] = uname.strip() or 'Friend'
                d['phone'], f2p_c, hp_c = nums
                d['family'] = [{'name': f2n.strip() or 'Family', 'phone': f2p_c}] if f2p_c else []
                d['hospital'] = {'name': hn.strip() or 'Hospital', 'phone': hp_c} if hp_c else {}
                d['sos_delay'] = delay
                save()
                st.success('Settings saved!')
            else:
                st.warning('Enter valid phone numbers.')

    st.divider()
    st.subheader('Hackathon Demo Tools')
    c1, c2 = st.columns(2)
    if c1.button('✨ Load Demo Data', type="primary", use_container_width=True):
        load_demo_data()
        st.success('Demo data loaded!')
        st.rerun()
    if c2.button('🗑️ Reset All', use_container_width=True):
        d.update(json.loads(json.dumps(DEFAULT)))
        save()
        st.success('All data cleared.')
        st.rerun()

st.divider()
st.caption('ApnaCare • Hackathon Prototype • Local SQLite • Demo data only')
