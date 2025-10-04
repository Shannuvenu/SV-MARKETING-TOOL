# app.py — SV Facts Marketing Toolkit (Dark Theme + YT/IG Creator Suite)
# Author: VenugAAdu x ChatGPT
# Run: streamlit run app.py

import io, re, math, textwrap, base64, qrcode, random
from datetime import datetime, timedelta, date, time as dtime
from dateutil.relativedelta import relativedelta

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from wordcloud import WordCloud
import matplotlib.pyplot as plt

# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="SV Facts Marketing Toolkit", page_icon="🛠️", layout="wide")

# ---------- THEME TOGGLE ----------
if "dark" not in st.session_state:
    st.session_state.dark = True

def inject_css(dark=True):
    if dark:
        bg = "#0b1220"; card="#111827"; text="#e5e7eb"; sub="#9ca3af"; border="#1f2937"; primary="#0ea5e9"
    else:
        bg = "#f8fafc"; card="#ffffff"; text="#111827"; sub="#6b7280"; border="#e5e7eb"; primary="#0ea5e9"
    st.markdown(f"""
    <style>
      html, body, [data-testid="stAppViewContainer"] {{
        background:{bg};
      }}
      .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp, p, label, span {{
        color:{text} !important;
      }}
      .small {{ color:{sub} !important; font-size:.85rem; }}
      .card {{
        border:1px solid {border}; border-radius:16px; padding:16px; background:{card};
      }}
      .kpi {{ border:1px solid {border}; border-radius:14px; padding:14px; background:{card}; }}
      .badge {{
        display:inline-block; padding:.2rem .5rem; border-radius:999px; background:{primary}; color:white; font-size:.75rem; margin-left:.35rem;
      }}
      div.block-container {{ padding-top: 1.2rem; }}
      .stButton>button {{ border-radius: 10px; padding: 0.5rem 1rem; }}
      .pill {{ background:{primary}; color:white; border-radius:999px; padding:.2rem .6rem; font-size:.75rem; }}
    </style>
    """, unsafe_allow_html=True)

inject_css(st.session_state.dark)

# ---------- STATE ----------
def ss_get(key, default):
    if key not in st.session_state: st.session_state[key] = default
    return st.session_state[key]

BRAND = ss_get("brand", {
    "name": "SV Facts",
    "voice": "Confident, street-smart, Telugu-English mix, attitude-filled but respectful.",
    "usp": ["Budget-friendly", "Fast delivery", "No-questions returns"],
    "audience": "18-34, India Tier-1/2, mobile-first",
    "keywords": ["reliable", "value-for-money", "trendy", "trust"],
})

# ---------- UTILITIES ----------
def slugify(s): return re.sub(r'[^a-z0-9]+','-', s.strip().lower()).strip("-")
def safe_int(x, d=0):
    try: return int(x)
    except: return d

def estimate_sentiment(text):
    pos = ["good","great","love","awesome","fast","best","happy","value","recommend","nice","super","perfect","wow"]
    neg = ["bad","worst","late","slow","hate","poor","terrible","waste","refund","broken","dirty","fake","scam"]
    t = text.lower()
    score = sum(w in t for w in pos) - sum(w in t for w in neg)
    if score > 0: return "Positive", score
    if score < 0: return "Negative", score
    return "Neutral", 0

def gen_hashtags(seed, n=10):
    tokens = [t.strip().lower() for t in re.split(r'[,/| ]+', seed) if t.strip()]
    base = set()
    for t in tokens:
        base.update({t, f"{t}sale", f"{t}india", f"{t}offer", f"buy{t}", f"{t}trend"})
    base.update({"desi", "trending", "viral", "indianbrand", "budgetbuy", "dealalert", "madeinindia"})
    out = [f"#{x}" for x in sorted(base)]
    random.shuffle(out)
    return out[:n]

def make_qr(url):
    img = qrcode.make(url)
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    return buf

def insight_bullets(df, clicks_col="Clicks", spend_col="Spend", conv_col="Conversions", imp_col="Impressions"):
    pts = []
    if imp_col in df and clicks_col in df:
        ctr = (df[clicks_col].sum() / max(1, df[imp_col].sum()))*100
        pts.append(f"Average CTR ≈ **{ctr:.2f}%**.")
    if spend_col in df and clicks_col in df:
        cpc = (df[spend_col].sum() / max(1, df[clicks_col].sum()))
        pts.append(f"Average CPC ≈ **₹{cpc:.2f}**.")
    if spend_col in df and conv_col in df:
        cpa = (df[spend_col].sum() / max(1, df[conv_col].sum()))
        pts.append(f"Cost per Acquisition ≈ **₹{cpa:.2f}**.")
    if conv_col in df and clicks_col in df:
        cr = (df[conv_col].sum() / max(1, df[clicks_col].sum()))*100
        pts.append(f"Conversion Rate ≈ **{cr:.2f}%**.")
    if spend_col in df and "Revenue" in df:
        roas = (df["Revenue"].sum() / max(1, df[spend_col].sum()))
        pts.append(f"ROAS ≈ **{roas:.2f}x**.")
    if not pts: pts = ["Upload columns: Impressions, Clicks, Spend, Conversions, Revenue (optional) for insights."]
    return pts

def sample_comments_df():
    return pd.DataFrame({"comment": [
        "Love the quality and fast delivery!",
        "Worst packaging. I want refund.",
        "Nice price point, value for money.",
        "Delivery was late and support slow.",
        "Awesome colors. Perfect fit. Recommend.",
        "Fake product? Not sure, looks poor.",
        "Great deal alert – wow!"
    ]})

def sample_ads_df():
    return pd.DataFrame({
        "Date":[(date.today()-timedelta(days=i)).isoformat() for i in range(7)][::-1],
        "Campaign":["Diwali Blast"]*7,
        "Impressions":[10000,12000,9000,15000,13000,16000,11000],
        "Clicks":[500,540,430,680,600,700,520],
        "Spend":[3500,3700,3100,4500,4200,5000,3800],
        "Conversions":[40,42,30,55,51,60,45],
        "Revenue":[12000,12600,9000,16500,15300,18000,13500]
    })

def sample_influencers_df():
    return pd.DataFrame({
        "handle":["@fitteju","@techbunny","@dealrider","@stylekajal"],
        "followers":[120000,80000,60000,150000],
        "avg_likes":[6000,2400,1800,7500],
        "avg_comments":[300,120,90,420],
        "avg_reach":[50000,35000,28000,70000],
        "cost_per_post":[12000,9000,6000,18000],
    })

# ---------- SIDEBAR ----------
with st.sidebar:
    st.header("🛡️ Brand Vault")
    BRAND["name"]   = st.text_input("Brand name", BRAND["name"])
    BRAND["voice"]  = st.text_area("Brand voice (tone)", BRAND["voice"])
    usp = st.text_area("USPs (comma separated)", ", ".join(BRAND["usp"]))
    BRAND["usp"] = [u.strip() for u in usp.split(",") if u.strip()]
    BRAND["audience"] = st.text_input("Target audience (one line)", BRAND["audience"])
    kw = st.text_area("Brand keywords (comma separated)", ", ".join(BRAND["keywords"]))
    BRAND["keywords"] = [k.strip() for k in kw.split(",") if k.strip()]

    st.markdown("---")
    st.toggle("🌙 Dark mode", value=st.session_state.dark, key="dark", on_change=lambda: inject_css(st.session_state.dark))
    st.markdown("---")

    page = st.radio("Modules", [
        "Content Studio",
        "YouTube Studio",
        "Thumbnail Maker",
        "Instagram Toolkit",
        "Best Time to Post",
        "Comment Reply Assistant",
        "Sentiment Analyzer",
        "Ad Analytics",
        "Influencer Shortlist",
        "Email/WhatsApp Builder",
        "UTM Builder",
        "A/B Test Planner",
        "Content Calendar",
        "Persona Generator",
        "Help & Sample Data"
    ])

st.title("🛠️ SV Facts Marketing Toolkit")
st.caption("Built by VenugAAdu — practical, creator-first growth toolkit.")

# ---------- MODULES ----------

# 1) CONTENT STUDIO (unchanged core, slightly refined)
if page == "Content Studio":
    st.subheader("🎯 Content Studio")
    colA, colB = st.columns([1,1])
    with colA:
        product = st.text_input("Product / Offer", "Premium Sofa (3-seater)")
        benefit = st.text_input("Core Benefit", "Hotel-like comfort at home")
        angle = st.selectbox("Angle", ["Value", "Luxury", "Speed/Delivery", "Festive", "Trust/Testimonial", "Problem-Solution"])
        platform = st.selectbox("Platform", ["Instagram", "YouTube Shorts", "Facebook", "X/Twitter", "LinkedIn"])
        seed_tags = st.text_input("Seed keywords (comma separated)", "sofa, furniture, home, comfort, budget")
        hcount = st.slider("Hashtag count", 6, 20, 10)
    with colB:
        cta = st.selectbox("Call-to-Action", ["Shop Now", "DM to Order", "Limited Offer", "Learn More", "Visit Store"])
        discount = st.text_input("Discount / Hook (optional)", "Festival Sale 20% OFF")
        locality = st.text_input("Locality (optional)", "Bengaluru")
        vibe = st.selectbox("Vibe", ["Attitude (VenugAAdu)", "Friendly", "Professional", "Emotional", "Minimal"])

    if st.button("Generate Post Kit"):
        tone = BRAND["voice"]
        hook = {
            "Value": f"{discount} — Top-tier comfort without top-tier price.",
            "Luxury": "Sit like a king, in your living room.",
            "Speed/Delivery": f"Order today, relax by {locality} sunset." if locality else "Order today, relax by sunset.",
            "Festive": f"Festive vibes + {discount} — ghar ko hotel-feel!",
            "Trust/Testimonial": "“Didn’t expect this quality at this price.” – 2,000+ happy homes",
            "Problem-Solution": "Back pain after 9–5? Switch to hotel-grade cushioning."
        }[angle]
        caption = f"""**{hook}**
{benefit}. Crafted for {BRAND['audience']}.
USPs: {", ".join(BRAND['usp'])}.
Tone: {tone}
"""
        if locality.strip():
            caption += f"\nServing: **{locality}**."
        caption += f"\nCTA: **{cta}**."

        hashtags = " ".join(gen_hashtags(seed_tags + "," + product, n=hcount))
        carousel = [
            "Slide 1: Problem vs. After (visual before/after).",
            "Slide 2: 3 key benefits with icons.",
            "Slide 3: Social proof (ratings/testimonial).",
            "Slide 4: Offer + urgency (ends Sunday).",
            "Slide 5: CTA + QR/Link."
        ]
        reels_script = f"""[0-3s] Hook: {hook}
[3-7s] Show product close-ups + price pop.
[7-12s] Benefits: {benefit} | USPs: {", ".join(BRAND['usp'][:2])}
[12-15s] CTA: {cta} • {discount if discount else ""}"""

        st.markdown("#### ✍️ Caption")
        st.code(caption.strip())
        st.markdown("#### #️⃣ Hashtags")
        st.code(hashtags)
        st.markdown("#### 🖼️ Carousel Plan")
        st.write("\n".join([f"- {x}" for x in carousel]))
        st.markdown("#### 🎬 Reels Script (15s)")
        st.code(reels_script)

# 2) YOUTUBE STUDIO (new)
elif page == "YouTube Studio":
    st.subheader("🎥 YouTube Studio (Titles • Descriptions • Chapters • Community Post)")

    topic = st.text_input("Video topic/keyword", "Best Sofas Under ₹20,000 (2025)")
    angle = st.selectbox("Angle", ["Review", "Top 5 List", "Tutorial/How-to", "Story/Case Study", "Myth vs Fact", "Before/After"])
    duration = st.slider("Video duration (minutes)", 3, 20, 8)
    aov = st.text_input("Primary offer/CTA (optional)", "Shop link in description + DM 'SOFA' for advice")

    if st.button("Generate YouTube Pack"):
        # Titles
        titles = [
            f"{topic} — Don’t Buy Before Watching This!",
            f"{topic}: Honest Review (No Sponsor Talk)",
            f"{topic} | Real Comfort Test & Buyer Guide",
            f"{topic} (2025) — Top Picks + Hidden Gems",
            f"{topic}: Budget vs Premium — What’s Worth It?"
        ]
        # Description
        desc = f"""🎯 **What you'll learn:**  
• Real comfort check, build quality, value score  
• Who should buy / avoid  
• Alternatives & care tips

🛍️ **Deals & Links:**  
• Sofa picks & offers → [your link]  
• {BRAND['name']} assistance: {aov if aov else "DM on Instagram"}

🧠 **Why trust {BRAND['name']}?**  
{", ".join(BRAND['usp'])}. Built for {BRAND['audience']}.

👍 Like • 🔔 Subscribe • ✍️ Comment your city!
"""
        # Tags
        base_tags = [w.strip().lower() for w in re.split(r'[, ]+', topic) if w.strip()]
        tags = sorted(set(base_tags + ["sofa review", "home furniture india", "budget sofa", "best sofa 2025", "living room ideas"]))
        # Chapters (every ~ {duration} minutes / 6 cuts)
        cuts = max(4, min(10, 1 + duration//2))
        secs = np.linspace(0, duration*60, cuts, dtype=int)
        chapters = []
        labels_pool = ["Intro", "Quick Specs", "Comfort Test", "Build & Fabric", "Pros & Cons", "Buyer Types", "Alternatives", "Care Tips", "Verdict"]
        for i, s in enumerate(secs):
            mm = s // 60; ss = s % 60
            label = labels_pool[i] if i < len(labels_pool) else f"Part {i+1}"
            chapters.append(f"{mm:02d}:{ss:02d} {label}")

        # Community post
        poll = f"""Community Poll:
Which matters most in a sofa?
- Comfort
- Fabric durability
- Look & design
- Price
- Delivery speed
(We’ll pick one voter for a surprise!)"""

        st.markdown("#### 🏷️ Title Ideas")
        st.write("\n".join([f"- {t}" for t in titles]))
        st.markdown("#### 📝 Description")
        st.code(desc)
        st.markdown("#### 🔖 Tags")
        st.code(", ".join(tags))
        st.markdown("#### ⏱️ Chapters")
        st.code("\n".join(chapters))
        st.markdown("#### 🗳️ Community Post")
        st.code(poll)

    st.markdown("##### Quick SEO Check (score is heuristic)")
    yt_title = st.text_input("Paste a title to score", "")
    if yt_title:
        score = 50
        if any(x in yt_title.lower() for x in ["2025","guide","review","best","top"]): score += 15
        if len(yt_title) >= 35 and len(yt_title) <= 70: score += 20
        if ":" in yt_title or "-" in yt_title: score += 5
        st.metric("SEO Score", f"{min(score, 100)} / 100")

# 3) THUMBNAIL MAKER (new)
elif page == "Thumbnail Maker":
    st.subheader("🖼️ Thumbnail Maker (1280×720 PNG)")
    bg_color = st.color_picker("Background color", "#0ea5e9")
    title = st.text_input("Main text (big)", "BEST SOFAS UNDER ₹20K")
    sub = st.text_input("Sub text (small)", "VenugAAdu’s 2025 Picks")
    upload_bg = st.file_uploader("Optional: upload background image", type=["png","jpg","jpeg"])

    if st.button("Generate Thumbnail"):
        W,H = 1280,720
        if upload_bg:
            img = Image.open(upload_bg).convert("RGB").resize((W,H))
            overlay = Image.new("RGBA",(W,H),(0,0,0,120))
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        else:
            img = Image.new("RGB",(W,H), bg_color)

        draw = ImageDraw.Draw(img)
        try:
            # Try default fonts present in many systems; Pillow will fallback if unavailable.
            font_big = ImageFont.truetype("arial.ttf", 90)
            font_small = ImageFont.truetype("arial.ttf", 46)
        except:
            font_big = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # Title
        tw, th = draw.textbbox((0,0), title, font=font_big)[2:]
        draw.text(((W-tw)//2, H//3 - th//2), title, fill="white", font=font_big, stroke_width=3, stroke_fill="black")

        # Sub
        sw, sh = draw.textbbox((0,0), sub, font=font_small)[2:]
        draw.text(((W-sw)//2, H//3 + th//2 + 30), sub, fill="white", font=font_small, stroke_width=2, stroke_fill="black")

        buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
        st.image(buf, caption="Preview", use_column_width=True)
        st.download_button("Download PNG", buf, file_name=f"thumbnail_{slugify(title)}.png", mime="image/png")

# 4) INSTAGRAM TOOLKIT (new)
elif page == "Instagram Toolkit":
    st.subheader("📱 Instagram Toolkit (Bio • Carousel • Reel Script • Hashtag Packs)")

    handle = st.text_input("IG handle (for style reference only)", "@svfacts")
    niche = st.text_input("Niche keywords (comma)", "sofa, furniture, home decor, comfort")
    link = st.text_input("Link-in-bio (optional)", "https://example.com")
    if st.button("Generate IG Assets"):
        # Bio
        bio = f"""{BRAND['name']} • {random.choice(['Comfort • Value • Trust','Affordable Luxury','Home Upgrade Daily'])}
{', '.join(BRAND['usp'][:2])}
👇 {link if link else 'DM “SOFA” for help'}"""
        # Carousel
        carousel = [
            "S1: Hook — STOP scrolling (Before/After living room).",
            "S2: 3 Problems — back pain, heat, cheap foam.",
            "S3: Solution — hotel-grade cushion, breathable fabric, 2-yr warranty.",
            "S4: Social proof — 2,000+ happy homes (rating 4.7/5).",
            "S5: Offer + CTA — Ends Sunday, DM 'SOFA' / tap link."
        ]
        # Reel
        reel = f"""[0-2s] Close-up bounce sit test + caption: "Comfort check ✅"
[2-6s] Cut to fabric rub test; text: "No peeling"
[6-10s] Price pop + value: "{random.choice(['Under ₹20k','EMI ₹999/month','Festival 20% OFF'])}"
[10-13s] Social proof overlay: "2,000+ homes"
[13-15s] CTA: "DM 'SOFA'" • Link in bio"""
        # Hashtag packs
        tags = gen_hashtags(niche, n=14)
        packs = {
            "Reach": " ".join(tags[:10]),
            "Niche": " ".join(["#furniture #homedecor #sofa #livingroom #interior #budgetbuy #madeinindia #comfort #value #design"]),
            "Local": " ".join([f"#{city}" for city in ["bengaluru","karnataka","india","jayanagar"]] + ["#localbrand","#supportsmall"])
        }

        st.markdown("#### ✍️ Bio")
        st.code(bio)
        st.markdown("#### 🖼️ Carousel Outline")
        st.write("\n".join([f"- {x}" for x in carousel]))
        st.markdown("#### 🎬 Reel Script (15s)")
        st.code(reel)
        st.markdown("#### #️⃣ Hashtag Packs")
        for k,v in packs.items():
            st.write(f"**{k}:**")
            st.code(v)

# 5) BEST TIME TO POST (new)
elif page == "Best Time to Post":
    st.subheader("⏰ Best Time to Post (from your past engagement CSV)")
    st.caption("CSV columns supported: date, time, likes, comments (time as HH:MM or HH:MM:SS)")
    up = st.file_uploader("Upload CSV", type=["csv"])
    if up:
        df = pd.read_csv(up)
        # normalize
        if "date" in df:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
        else:
            st.error("Missing 'date' column"); df=None
        if df is not None and "time" in df:
            df["time"] = df["time"].astype(str).str.slice(0,5)
        if df is not None and {"likes","comments"}.issubset(df.columns):
            df["eng"] = df["likes"].fillna(0) + df["comments"].fillna(0)
            df["weekday"] = df["date"].dt.day_name()
            df["hour"] = df["time"].str.slice(0,2).astype(int)

            w = df.groupby("weekday")["eng"].mean().sort_values(ascending=False)
            h = df.groupby("hour")["eng"].mean().sort_values(ascending=False)

            col = st.columns(2)
            with col[0]:
                st.markdown("#### 📅 By Weekday (avg engagement)")
                st.dataframe(w.reset_index(), use_container_width=True)
            with col[1]:
                st.markdown("#### 🕒 By Hour (avg engagement)")
                st.dataframe(h.reset_index(), use_container_width=True)

            best_weekdays = w.head(3).index.tolist()
            best_hours = h.head(3).index.tolist()
            st.success(f"Recommended slots → Days: {best_weekdays} • Hours: {best_hours}")
        else:
            st.info("Need columns: date, time, likes, comments")

# 6) COMMENT REPLY ASSISTANT (new)
elif page == "Comment Reply Assistant":
    st.subheader("💬 Comment Reply Assistant (Templates from CSV)")
    st.caption("CSV needs a 'comment' column. Get quick, brand-voice replies for IG/YT.")
    up = st.file_uploader("Upload comments CSV", type=["csv"])
    df = None
    if st.button("Load sample"):
        df = sample_comments_df()
    if up: df = pd.read_csv(up)

    if df is not None and "comment" in df:
        st.dataframe(df.head(20), use_container_width=True)
        replies = []
        for c in df["comment"].astype(str).tolist():
            sent, score = estimate_sentiment(c)
            if sent == "Positive":
                r = f"❤️ Thanks! Glad you loved it. More picks coming — stay tuned! — {BRAND['name']}"
            elif sent == "Negative":
                r = f"🙏 Sorry about this. DM us your order ID — we’ll make it right, fast. — {BRAND['name']}"
            else:
                r = f"Thanks for commenting! If you need help choosing, DM 'HELP' — we’ll guide you. — {BRAND['name']}"
            replies.append({"comment": c, "sentiment": sent, "reply": r})
        out = pd.DataFrame(replies)
        st.markdown("#### ✍️ Suggested Replies")
        st.dataframe(out, use_container_width=True)
        st.download_button("Download replies.csv", out.to_csv(index=False).encode("utf-8"), "replies.csv", "text/csv")
    else:
        st.info("Upload a CSV or click 'Load sample'.")

# 7) SENTIMENT ANALYZER
elif page == "Sentiment Analyzer":
    st.subheader("💬 Sentiment Analyzer")
    up = st.file_uploader("Upload CSV with a 'comment' column", type=["csv"])
    if st.button("Load sample comments"):
        df = sample_comments_df()
    else:
        df = None
    if up: df = pd.read_csv(up)

    if df is not None and "comment" in df:
        df["sentiment"], df["sent_score"] = zip(*df["comment"].astype(str).map(estimate_sentiment))
        c1,c2,c3 = st.columns(3)
        c1.metric("Total", len(df))
        c2.metric("Positive", (df["sentiment"]=="Positive").sum())
        c3.metric("Negative", (df["sentiment"]=="Negative").sum())
        st.dataframe(df, use_container_width=True)

        if st.checkbox("Show wordcloud"):
            text = " ".join(df["comment"].astype(str).tolist())
            wc = WordCloud(width=900, height=350, background_color="white").generate(text)
            fig = plt.figure(figsize=(9,3))
            plt.imshow(wc); plt.axis("off")
            st.pyplot(fig)

        n = st.slider("Top keywords (n-gram size)",1,3,2)
        tokens = []
        for c in df["comment"].astype(str):
            arr = [w for w in re.findall(r"[a-zA-Z]{3,}", c.lower())]
            grams = [" ".join(arr[i:i+n]) for i in range(len(arr)-n+1)]
            tokens += grams
        top = pd.Series(tokens).value_counts().head(15).reset_index()
        top.columns = [f"{n}-gram","count"]
        st.markdown("#### 🔎 Top phrases")
        st.dataframe(top, use_container_width=True)
        st.download_button("Download scored CSV", df.to_csv(index=False).encode("utf-8"),
                           file_name="sentiment_scored.csv", mime="text/csv")
    else:
        st.info("Upload a CSV or click 'Load sample comments'.")

# 8) AD ANALYTICS
elif page == "Ad Analytics":
    st.subheader("📈 Ad Analytics Dashboard")
    up = st.file_uploader("Upload CSV (Impressions, Clicks, Spend, Conversions, Revenue optional, Date optional)", type=["csv"])
    use_sample = st.checkbox("Use sample Diwali dataset", value=True if not up else False)
    df = None
    if use_sample: df = sample_ads_df()
    if up: df = pd.read_csv(up)
    if df is None:
        st.info("Upload your performance CSV or enable sample.")
    else:
        st.dataframe(df.head(20), use_container_width=True)
        k1,k2,k3,k4,k5 = st.columns(5)
        impr = df.get("Impressions", pd.Series([0])).sum()
        clicks = df.get("Clicks", pd.Series([0])).sum()
        spend = df.get("Spend", pd.Series([0.0])).sum()
        conv = df.get("Conversions", pd.Series([0])).sum()
        rev = df.get("Revenue", pd.Series([0.0])).sum()
        ctr = (clicks/max(1,impr))*100
        cpc = spend/max(1,clicks)
        cpa = spend/max(1,conv)
        roas = rev/max(1,spend)
        k1.metric("Impressions", f"{impr:,}")
        k2.metric("Clicks", f"{clicks:,}", f"{ctr:.2f}% CTR")
        k3.metric("Spend (₹)", f"{spend:,.0f}")
        k4.metric("CPA (₹)", f"{cpa:,.2f}")
        k5.metric("ROAS (x)", f"{roas:.2f}")
        st.markdown("#### 🤖 Auto Insights")
        for p in insight_bullets(df):
            st.write("• " + p)
        if "Date" in df and "Clicks" in df:
            fig = plt.figure(figsize=(8,3))
            plt.plot(pd.to_datetime(df["Date"]), df["Clicks"])
            plt.title("Clicks over time"); plt.xlabel("Date"); plt.ylabel("Clicks")
            st.pyplot(fig)

# 9) INFLUENCER SHORTLIST
elif page == "Influencer Shortlist":
    st.subheader("🤝 Influencer Shortlist & ROI")
    up = st.file_uploader("Upload CSV (handle, followers, avg_likes, avg_comments, avg_reach, cost_per_post)", type=["csv"])
    df = None
    col = st.columns(2)
    if col[0].button("Load sample influencers"):
        df = sample_influencers_df()
    if up: df = pd.read_csv(up)
    if df is not None:
        df["eng_rate_%"] = ((df["avg_likes"]+df["avg_comments"]) / df["followers"]) * 100
        df["fake_score"] = np.clip((df["followers"]/np.maximum(df["avg_reach"],1)) * (1/np.maximum(df["eng_rate_%"],0.01)), 0, 100)
        aov = st.number_input("Avg order value (₹)", 500.0)
        conv_rate = st.number_input("Conv rate from reach (%)", 0.7)
        df["est_orders"] = (df["avg_reach"] * (conv_rate/100.0))
        df["est_revenue"] = df["est_orders"] * aov
        df["ROI_x"] = df["est_revenue"] / np.maximum(df["cost_per_post"],1)
        st.dataframe(df.sort_values("ROI_x", ascending=False), use_container_width=True)
        st.download_button("Download shortlist CSV", df.to_csv(index=False).encode("utf-8"),
                           "influencer_shortlist.csv", "text/csv")
    else:
        st.info("Upload CSV or load sample.")

# 10) EMAIL / WHATSAPP BUILDER
elif page == "Email/WhatsApp Builder":
    st.subheader("✉️ Email & WhatsApp Campaign Builder")
    col = st.columns(2)
    with col[0]:
        campaign = st.text_input("Campaign name", "Diwali Mega Sale")
        offer = st.text_input("Offer line", "Flat 20% OFF + Free Delivery")
        link = st.text_input("Landing URL", "https://example.com/diwali")
        segment = st.text_area("Segment notes", "Warm audience: past 90 days buyers")
    with col[1]:
        tone = st.selectbox("Tone", ["Friendly", "Urgent", "Premium", "Minimal", "Attitude"])
        footer = st.text_input("Footer / Signature", f"— Team {BRAND['name']}")
        add_qr = st.checkbox("Attach QR for URL", True)
    if st.button("Generate Templates"):
        subj = {
            "Friendly": f"{campaign}: Your favourites are on sale 🎉",
            "Urgent": f"Ends soon: {offer}",
            "Premium": f"Handpicked for you — {offer}",
            "Minimal": f"{campaign} • {offer}",
            "Attitude": f"Don’t scroll. Upgrade now. {offer}"
        }[tone]
        email_body = f"""Hi {{first_name}},

{offer}.
Why you'll love it: {", ".join(BRAND['usp'])}.
Shop here → {link}

{footer}
"""
        whatsapp = f"""{offer} 🛍️
Best for: {BRAND['audience']}
USP: {", ".join(BRAND['usp'][:2])}
Tap to shop: {link}"""
        st.markdown("#### 📬 Subject")
        st.code(subj)
        st.markdown("#### 📨 Email Body (mail-merge ready)")
        st.code(email_body)
        st.markdown("#### 💬 WhatsApp Copy")
        st.code(whatsapp)
        if add_qr:
            buf = make_qr(link)
            st.image(buf, caption="QR to Landing URL", use_column_width=False)

# 11) UTM BUILDER
elif page == "UTM Builder":
    st.subheader("🔗 UTM Link Builder + QR")
    base = st.text_input("Base URL", "https://example.com/product/sofa")
    source = st.text_input("utm_source", "instagram")
    medium = st.text_input("utm_medium", "cpc")
    campaign = st.text_input("utm_campaign", "diwali_2025")
    content = st.text_input("utm_content (optional)", "hook1")
    term = st.text_input("utm_term (optional)", "")
    if st.button("Build Link"):
        params = [f"utm_source={source}", f"utm_medium={medium}", f"utm_campaign={campaign}"]
        if content.strip(): params.append(f"utm_content={content}")
        if term.strip(): params.append(f"utm_term={term}")
        sep = "&" if "?" in base else "?"
        url = base + sep + "&".join(params)
        st.code(url)
        buf = make_qr(url); st.image(buf, caption="QR Code", use_column_width=False)
        st.download_button("Download QR PNG", buf, file_name=f"utm_{slugify(campaign)}.png", mime="image/png")

# 12) A/B TEST PLANNER
elif page == "A/B Test Planner":
    st.subheader("🧪 A/B Test Planner")
    hyp = st.text_input("Hypothesis", "Changing CTA to 'Shop Now' increases CTR")
    baseline = st.number_input("Baseline rate (%)", 3.0)
    uplift = st.number_input("Minimum detectable uplift (%)", 20.0)
    alpha = st.selectbox("Significance (alpha)", [0.1,0.05,0.01], index=1)
    power = st.selectbox("Power", [0.8, 0.9, 0.95], index=0)
    if st.button("Estimate Sample Size"):
        p1 = baseline/100.0
        p2 = p1*(1+uplift/100.0)
        z_alpha = {0.1:1.64, 0.05:1.96, 0.01:2.58}[alpha]
        z_power = {0.8:0.84, 0.9:1.28, 0.95:1.64}[power]
        pooled = (p1*(1-p1) + p2*(1-p2))
        n = ((z_alpha*math.sqrt(2*pooled) + z_power*math.sqrt(p1*(1-p1)+p2*(1-p2)))**2) / ((p2-p1)**2)
        st.metric("Estimated sample per variant", f"{math.ceil(n):,}")
        st.caption("Heuristic only; use stats lib for exact needs.")
    st.markdown("#### Result Logger")
    col = st.columns(4)
    with col[0]: clicks_A = st.number_input("Clicks A", 0)
    with col[1]: conv_A = st.number_input("Conversions A", 0)
    with col[2]: clicks_B = st.number_input("Clicks B", 0)
    with col[3]: conv_B = st.number_input("Conversions B", 0)
    if st.button("Compare"):
        crA = (conv_A/max(1,clicks_A))*100
        crB = (conv_B/max(1,clicks_B))*100
        lift = crB - crA
        st.write(f"CR A: **{crA:.2f}%** | CR B: **{crB:.2f}%** | Lift: **{lift:.2f} pp**")
        st.info("For significance testing, export data to a stats tool; this app stays lightweight.")

# 13) CONTENT CALENDAR
elif page == "Content Calendar":
    st.subheader("🗓️ 30-Day Content Calendar")
    start = st.date_input("Start date", date.today())
    pillars = st.text_input("Content pillars (comma)", "Education, Trust, Offer, Community")
    platforms = st.multiselect("Platforms", ["Instagram","YouTube Shorts","LinkedIn","Facebook","X/Twitter"], default=["Instagram","YouTube Shorts"])
    if st.button("Generate Calendar"):
        p = [x.strip() for x in pillars.split(",") if x.strip()]
        rows = []
        for i in range(30):
            d = start + timedelta(days=i)
            pillar = p[i % len(p)]
            hook = random.choice(["Before/After","Myth vs Fact","3 Tips","Quick Demo","Customer Reaction","Behind the Scenes"])
            topic = random.choice(BRAND["keywords"])
            for pltfm in platforms:
                rows.append({
                    "date": d.isoformat(),
                    "platform": pltfm,
                    "pillar": pillar,
                    "idea": f"{hook} • {topic}",
                    "cta": random.choice(["Shop Now","DM 'SOFA'","Save this","Comment your city","Tag a friend"]),
                })
        cal = pd.DataFrame(rows)
        st.dataframe(cal, use_container_width=True)
        st.download_button("Download CSV", cal.to_csv(index=False).encode("utf-8"), "content_calendar.csv", "text/csv")

# 14) PERSONA GENERATOR
elif page == "Persona Generator":
    st.subheader("🧑‍💼 ICP → Persona")
    title = st.text_input("Persona title", "First-jobber Fashionista")
    age = st.text_input("Age range", "19–27")
    city = st.text_input("City", "Bengaluru")
    income = st.text_input("Income", "₹20k–60k / month")
    pains = st.text_area("Pain points (comma)", "Budget, Quality, Quick delivery, Easy returns")
    goals = st.text_area("Goals (comma)", "Value deals, Trending looks, Brand trust")
    if st.button("Generate Persona"):
        pains_l = [x.strip() for x in pains.split(",") if x.strip()]
        goals_l = [x.strip() for x in goals.split(",") if x.strip()]
        st.markdown(f"""
**{title}** <span class="badge">Persona</span>  
- **Age**: {age}  
- **City**: {city}  
- **Income**: {income}  
- **Motivation**: {', '.join(goals_l)}  
- **Barriers**: {', '.join(pains_l)}  
- **Tone that works**: {BRAND['voice']}  
- **Preferred hooks**: “Deal alert”, “Under budget”, “Fast delivery”, “No stress returns”
""", unsafe_allow_html=True)

# 15) HELP & SAMPLE DATA
elif page == "Help & Sample Data":
    st.subheader("🧪 Sample Data & Tips")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Show sample comments"):
            st.dataframe(sample_comments_df(), use_container_width=True)
        if st.button("Show sample ads"):
            st.dataframe(sample_ads_df(), use_container_width=True)
        if st.button("Show sample influencers"):
            st.dataframe(sample_influencers_df(), use_container_width=True)
    st.markdown("""
**Integrations (later):**
- Twilio/WhatsApp or Resend/email for sending.
- Google/Meta Ads APIs for auto-pulling reports.

**Creator Flow (recommended):**
1) Plan in **Content Calendar** →  
2) Draft assets in **YouTube Studio & Instagram Toolkit** →  
3) Make visuals in **Thumbnail Maker** →  
4) Publish & track with **Ad Analytics** →  
5) Engage using **Comment Reply Assistant** →  
6) Improve with **Best Time to Post** + **A/B Test** →  
7) Keep pulse via **Sentiment Analyzer**.
""")
