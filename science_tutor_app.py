import os
import random
import re
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import streamlit as st

st.set_page_config(page_title='Science Learning Tutor', page_icon='🔬')
st.title('🔬 Science Learning Tutor')
st.caption('HNC Applied Science | Cell Biology | Prototype for formative learning')
st.info('Prototype only. Do not enter names, student numbers, personal information or assessment submissions. AI-generated responses may contain errors.')

FACTS = {
 'mitochondria': 'Mitochondria generate ATP through aerobic respiration. The inner membrane houses the electron transport chain and ATP synthase; oxygen is the final electron acceptor.',
 'ribosomes': 'Ribosomes translate messenger RNA into polypeptides. Free ribosomes generally synthesise cytosolic proteins; ribosomes bound to rough ER make many secreted and membrane proteins.',
 'golgi': 'The Golgi apparatus modifies, sorts and packages proteins and lipids for transport.',
 'osmosis': 'Osmosis is the net movement of water across a selectively permeable membrane from higher water potential to lower water potential.',
 'membrane': 'The plasma membrane is a phospholipid bilayer containing proteins. It provides a selectively permeable boundary and supports transport and signalling.',
 'lysosome': 'Lysosomes contain hydrolytic enzymes and help degrade macromolecules and worn cellular components.',
 'nucleus': 'The nucleus stores most eukaryotic DNA. Transcription occurs in the nucleus, and nuclear pores regulate transport.'
}
QUESTIONS = [
 {'level': 1, 'q': 'Which organelle is the main site of aerobic ATP production in many eukaryotic cells?', 'options': ['Mitochondrion', 'Golgi apparatus', 'Lysosome'], 'correct': 'Mitochondrion', 'why': 'The mitochondrial inner membrane supports oxidative phosphorylation.'},
 {'level': 1, 'q': 'What is the main role of ribosomes?', 'options': ['Protein synthesis', 'Lipid storage', 'DNA replication'], 'correct': 'Protein synthesis', 'why': 'Ribosomes translate mRNA into polypeptides.'},
 {'level': 2, 'q': 'Which structure contains the electron transport chain?', 'options': ['Inner mitochondrial membrane', 'Outer nuclear membrane', 'Golgi lumen'], 'correct': 'Inner mitochondrial membrane', 'why': 'Electron transport complexes pump protons across the inner mitochondrial membrane.'},
 {'level': 2, 'q': 'What is a major role of the Golgi apparatus?', 'options': ['Modifying and sorting proteins', 'Producing ATP', 'Replicating DNA'], 'correct': 'Modifying and sorting proteins', 'why': 'The Golgi modifies and directs proteins to their destinations.'},
 {'level': 3, 'q': 'What happens directly to the electron transport chain when oxygen is unavailable?', 'options': ['Electron transfer eventually stops', 'ATP synthase makes more ATP', 'DNA replication accelerates'], 'correct': 'Electron transfer eventually stops', 'why': 'Oxygen is the terminal electron acceptor; without it, the chain cannot sustain electron flow.'},
 {'level': 3, 'q': 'If ATP synthase is inhibited, what is the most direct consequence?', 'options': ['Reduced ATP formation by chemiosmosis', 'Increased protein translation', 'Faster vesicle budding'], 'correct': 'Reduced ATP formation by chemiosmosis', 'why': 'ATP synthase uses the proton motive force to phosphorylate ADP.'}
]

def get_secret(name):
    try:
        return st.secrets.get(name, os.getenv(name, ''))
    except Exception:
        return os.getenv(name, '')

def ai_reply(messages):
    key = get_secret('AI_API_KEY')
    endpoint = get_secret('AI_API_URL')
    model = get_secret('AI_MODEL')
    if not (key and endpoint and model):
        return None
    system = ('You are a supportive Scottish HNC Applied Science tutor at SCQF level 7. '
              'Focus on cell biology. Give accurate, concise explanations, ask a checking question, '
              'and say when unsure. Do not claim to grade official assessments. '
              'Do not request or retain student personal information.')
    payload = json.dumps({'model': model, 'messages': [{'role': 'system', 'content': system}] + messages[-12:], 'temperature': 0.3, 'max_tokens': 500}).encode()
    req = Request(endpoint, data=payload, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(req, timeout=25) as r:
            result = json.load(r)
        return result['choices'][0]['message']['content']
    except (URLError, HTTPError, KeyError, ValueError, TimeoutError) as exc:
        return 'The AI service is temporarily unavailable. Try again later or use Practice mode.'

def demo_reply(text):
    t = text.lower()
    for term, answer in FACTS.items():
        if term in t or (term == 'mitochondria' and 'atp' in t):
            return answer + '\n\n**Check your understanding:** Can you explain why this structure is important?'
    return ('I can explain **mitochondria, ribosomes, the Golgi apparatus, osmosis, membranes, lysosomes or the nucleus**. '
            'Try asking: “How do mitochondria produce ATP?”')

mode = st.radio('Choose a learning activity', ['Ask the tutor', 'Adaptive practice'], horizontal=True)
if mode == 'Ask the tutor':
    if 'chat' not in st.session_state:
        st.session_state.chat = []
    if not (get_secret('AI_API_KEY') and get_secret('AI_API_URL') and get_secret('AI_MODEL')):
        st.warning('Guided demo mode: answers use a small, lecturer-editable topic bank. To enable open-ended AI conversation, configure an approved AI API in Streamlit secrets.')
    for msg in st.session_state.chat:
        with st.chat_message(msg['role']):
            st.write(msg['content'])
    question = st.chat_input('Ask a cell biology question', max_chars=1000)
    if question:
        st.session_state.chat.append({'role': 'user', 'content': question})
        answer = ai_reply(st.session_state.chat) or demo_reply(question)
        st.session_state.chat.append({'role': 'assistant', 'content': answer})
        st.rerun()
    if st.button('Clear conversation'):
        st.session_state.chat = []
        st.rerun()
else:
    if 'level' not in st.session_state:
        st.session_state.level = 1
        st.session_state.score = 0
        st.session_state.attempts = 0
        st.session_state.question = None
        st.session_state.feedback = ''
    st.write(f"**Current level:** {st.session_state.level} of 3  |  **Correct:** {st.session_state.score}/{st.session_state.attempts}")
    if st.session_state.question is None:
        pool = [q for q in QUESTIONS if q['level'] == st.session_state.level]
        st.session_state.question = random.choice(pool)
    q = st.session_state.question
    st.subheader(q['q'])
    with st.form('answer_form'):
        choice = st.radio('Choose your answer', q['options'], index=None)
        submitted = st.form_submit_button('Check answer')
    if submitted:
        if choice is None:
            st.warning('Select an answer first.')
        else:
            correct = choice == q['correct']
            st.session_state.attempts += 1
            st.session_state.score += int(correct)
            st.session_state.level = min(3, st.session_state.level + 1) if correct else max(1, st.session_state.level - 1)
            st.session_state.feedback = ('✅ Correct. ' if correct else '❌ Not quite. ') + q['why']
            st.session_state.question = None
            st.rerun()
    if st.session_state.feedback:
        st.info(st.session_state.feedback)
    if st.button('Reset practice'):
        for k in ['level','score','attempts','question','feedback']:
            del st.session_state[k]
        st.rerun()
    st.caption('Practice results are held in the current browser session only; they are not saved as student records. Questions are illustrative and should be reviewed by the lecturer.')
