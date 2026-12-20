import os
import json

def answer(q, profile, tasks, key='', use_profile=False):
    s = q.casefold()
    if any(w in s for w in [
        'chest pain', 'cannot breathe', "can't breathe", 'difficulty breathing',
        'unconscious', 'stroke', 'severe bleeding', 'emergency', 'fainted',
        'heart attack', 'fell down', 'fallen', 'ambulance'
    ]):
        return 'Call 112 in India right now and contact a trusted person. Do not wait for the app.', 'Urgent guidance'

    if key or os.getenv('OPENAI_API_KEY'):
        try:
            from openai import OpenAI
            context = {
                'question': q,
                'reminders': tasks if use_profile else [],
                'profile': profile if use_profile else {}
            }
            result = OpenAI(api_key=key or os.getenv('OPENAI_API_KEY'), timeout=20, max_retries=0).chat.completions.create(
                model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                messages=[
                    {
                        'role': 'system',
                        'content': (
                            'You are ApnaCare, an accessible assistant for older adults. '
                            'Answer simply and warmly in the language asked. Never diagnose or prescribe. '
                            'Urgent symptoms require calling 112 in India. Keep answers short and clear.'
                        )
                    },
                    {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)}
                ],
                max_tokens=300
            )
            if result.choices[0].message.content:
                return result.choices[0].message.content, 'Live AI'
        except Exception:
            prefix = 'Live AI unavailable. Offline guidance: '
    else:
        prefix = ''

    if any(w in s for w in ['medicine', 'tablet', 'pill', 'prescription', 'dose', 'dawai', 'goli']):
        a = 'Use only medicines prescribed for you. Check your Health tab and ask your doctor or pharmacist about any missed dose.'
    elif any(w in s for w in ['appointment', 'doctor', 'hospital', 'clinic']):
        a = 'Tap the Doctors tab to find nearby clinics or call your saved doctors.'
    elif any(w in s for w in ['food', 'meal', 'breakfast', 'lunch', 'dinner', 'eat', 'khana']):
        a = 'Keep regular meal times and follow your doctor’s diet advice.'
    elif any(w in s for w in ['water', 'thirst', 'hydration', 'pani']):
        a = 'Drink water regularly unless your doctor has asked you to limit fluids.'
    elif any(w in s for w in ['fever', 'cough', 'pain', 'dizzy', 'dizziness', 'weak', 'sugar', 'diabetes', 'pressure']):
        a = 'Please contact your doctor for advice, especially if symptoms are new or getting worse. Do not change medicines on your own.'
    elif any(w in s for w in ['sleep', 'tired', 'neend']):
        a = 'Keep a regular sleep schedule. Let your doctor know if tiredness lasts more than a few days.'
    elif any(w in s for w in ['reminder', 'task']):
        a = 'Tap the Reminders tab to see your daily tasks and mark them complete.'
    else:
        a = 'I am in offline mode right now. You can ask about reminders, medicines, meals, or doctors—or add an API key in Settings. Say Hey ApnaCare anytime.'

    return prefix + a, 'Offline guidance'
