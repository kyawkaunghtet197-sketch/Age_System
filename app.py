import streamlit as st
import pandas as pd
from sqlalchemy import Column, Integer, String, Date, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime, date

# --- DATABASE SETUP ---
Base = declarative_base()
class Student(Base):
    __tablename__ = 'students'
    id = Column(Integer, primary_key=True)
    name = Column(String)
    grade = Column(String)
    gender = Column(String)
    dob = Column(Date)

engine = create_engine('sqlite:///school.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# --- UTILS ---
def parse_myanmar_date(date_str):
    if not date_str: return None
    for fmt in ('%d-%m-%Y', '%d/%m/%Y', '%d.%m.%Y'):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None

def calculate_age(dob, ref_date):
    """၆ လစည်းမျဉ်းဖြင့် အသက်တွက်ရန်"""
    if not dob or not ref_date: return 0
    
    # စုစုပေါင်း လ အရေအတွက်ကို အရင်တွက်သည်
    total_months = (ref_date.year - dob.year) * 12 + (ref_date.month - dob.month)
    
    # ရက်စွဲပါ ထည့်တွက်ရန် (ဥပမာ- မွေးရက်က Ref ရက်ထက် ကျော်နေရင် ၁ လ လျှော့သည်)
    if ref_date.day < dob.day:
        total_months -= 1
        
    years = total_months // 12
    remaining_months = total_months % 12
    
    # ၆ လစည်းမျဉ်း Logic: ၆ လနှင့်အထက်ဆိုလျှင် ၁ နှစ်တိုးသည်
    if remaining_months >= 6:
        return years + 1
    else:
        return years

# --- UI CONFIG (MOBILE FRIENDLY & DARK GREEN THEME) ---
st.set_page_config(page_title="School Data System", layout="wide")
st.markdown("""
    <style>
    @media (max-width: 640px) {
        .main .block-container { padding: 10px !important; }
        h1 { font-size: 22px !important; }
        h3 { font-size: 18px !important; }
        .stTable { font-size: 12px !important; }
    }
    .stApp { background-color: #002b1a; color: white; }
    [data-testid="stSidebar"] { background-color: #003d25; }
    
    /* Input Box Color Fix */
    .stTextInput>div>div>input, .stSelectbox>div>div>div {
        background-color: #e0e0e0 !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: bold !important;
    }
    ::placeholder { color: #666666 !important; opacity: 1; }

    /* Table Styling */
    .stTable { overflow-x: auto !important; display: block !important; }
    table { width: 100% !important; background-color: white !important; color: black !important; border-collapse: collapse !important; }
    th { background-color: #004d31 !important; color: white !important; padding: 10px !important; border: 1px solid #333 !important; }
    td { border: 1px solid #ddd !important; padding: 8px !important; text-align: center !important; color: black !important; }

    /* Button Styling */
    .stButton>button { 
        width: 100% !important; 
        background-color: #005c3c !important; 
        color: white !important; 
        border-bottom: 4px solid #001a10 !important;
        font-weight: bold !important;
    }
    .stButton>button:active { transform: translateY(2px) !important; border-bottom: none !important; }
    h1, h2, h3 { color: #00ff88 !important; }
    </style>
    """, unsafe_allow_html=True)

# --- NAVIGATION ---
st.sidebar.title("School App Menu")
menu = ["Data Entry", "Ages Summary", "Grade-wise Details", "Age Calculator"]
choice = st.sidebar.radio("သွားလိုသည့်ကဏ္ဍ ရွေးချယ်ပါ", menu)

# --- PAGE 1: DATA ENTRY ---
if choice == "Data Entry":
    st.header("ကျောင်းသားအသစ် စာရင်းသွင်းရန်")
    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("📝 Manual Entry")
        with st.form("manual_entry", clear_on_submit=True):
            name = st.text_input("အမည်")
            grade = st.text_input("အတန်း (KG, Grade 1 စသဖြင့်)")
            gender = st.selectbox("ကျား/မ", ["ကျား", "မ"])
            dob_input = st.text_input("မွေးသက္ကရာဇ် (DD-MM-YYYY)", placeholder="15-06-2015")
            if st.form_submit_button("သိမ်းဆည်းမည်"):
                dob_date = parse_myanmar_date(dob_input)
                if name and grade and dob_date:
                    new_s = Student(name=name.strip(), grade=grade.strip().upper(), gender=gender, dob=dob_date)
                    session.add(new_s)
                    session.commit()
                    st.success(f"{name} ကို စာရင်းသွင်းပြီးပါပြီ")
                else:
                    st.error("အချက်အလက်စစ်ဆေးပါ။")

    with col2:
        st.subheader("📊 Excel Import")
        uploaded_file = st.file_uploader("Excel ဖိုင်တင်ရန် (.xlsx)", type=["xlsx"])
        if uploaded_file:
            df = pd.read_excel(uploaded_file)
            for _, row in df.iterrows():
                new_s = Student(name=row['name'], grade=str(row['grade']).strip().upper(), gender=row['gender'], dob=pd.to_datetime(row['dob']).date())
                session.add(new_s)
            session.commit()
            st.success("Import အောင်မြင်ပါသည်")

    st.divider()
    if st.button("🗑️ ဒေတာအားလုံးဖျက်ရန်"):
        session.query(Student).delete()
        session.commit()
        st.rerun()

# --- PAGE 2: AGES SUMMARY ---
elif choice == "Ages Summary":
    st.header("အသက်အလိုက် အကျဉ်းချုပ် (၆ လစည်းမျဉ်း)")
    ref_input = st.text_input("သတ်မှတ်ရက်စွဲ (DD-MM-YYYY)", value="01-06-2026")
    ref_date = parse_myanmar_date(ref_input)
    if ref_date:
        data = session.query(Student).all()
        age_list = [calculate_age(s.dob, ref_date) for s in data]
        if age_list:
            summary_df = pd.Series(age_list).value_counts().sort_index().reset_index()
            summary_df.columns = ["အသက် (နှစ်)", "ဦးရေ"]
            st.table(summary_df)

# --- PAGE 3: GRADE-WISE DETAILS ---
elif choice == "Grade-wise Details":
    st.header("အတန်းအလိုက် အသေးစိတ်")
    ref_input = st.text_input("တွက်ချက်မည့် ရက်စွဲ", value="01-06-2026")
    ref_date = parse_myanmar_date(ref_input)
    if ref_date:
        data = session.query(Student).all()
        if data:
            all_grades = list(set([s.grade for s in data]))
            grades = sorted(all_grades, key=lambda x: (x != 'KG', x))
            for g in grades:
                st.markdown(f"### 📍 {g}")
                g_students = [s for s in data if s.grade == g]
                l_col, r_col = st.columns([1.2, 2.3])
                with l_col:
                    stats = {}
                    for s in g_students:
                        age = calculate_age(s.dob, ref_date)
                        if age not in stats: stats[age] = {"ကျား": 0, "မ": 0}
                        stats[age][s.gender] += 1
                    matrix_rows = [{"အသက်": f"{a} နှစ်", "ကျား": stats[a]["ကျား"], "မ": stats[a]["မ"], "စုစုပေါင်း": stats[a]["ကျား"]+stats[a]["မ"]} for a in sorted(stats.keys())]
                    st.table(pd.DataFrame(matrix_rows))
                with r_col:
                    details = [{"စဉ်": i+1, "အမည်": s.name, "ကျား/မ": s.gender, "အသက်": f"{calculate_age(s.dob, ref_date)} နှစ်", "မွေးရက်": s.dob.strftime('%d-%m-%Y')} for i, s in enumerate(g_students)]
                    st.table(pd.DataFrame(details))
                st.markdown("---")

# --- PAGE 4: AGE CALCULATOR ---
else:
    st.header("Manual Age Calculator (၆ လစည်းမျဉ်း)")
    colA, colB = st.columns(2)
    with colA: dob_txt = st.text_input("မွေးသက္ကရာဇ် (DD-MM-YYYY)")
    with colB: today_txt = st.text_input("နှိုင်းယှဉ်မည့်ရက်", value=datetime.now().strftime('%d-%m-%Y'))
    if dob_txt and today_txt:
        d1, d2 = parse_myanmar_date(dob_txt), parse_myanmar_date(today_txt)
        if d1 and d2:
            st.markdown(f"<h1 style='text-align: center; color: #00ff88;'>ရလဒ် - {calculate_age(d1, d2)} နှစ်</h1>", unsafe_allow_html=True)