import streamlit as st
import anthropic
import json

st.set_page_config(page_title="Movie Night 🎬", page_icon="🎬", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

.movie-card {
    background: #13131a;
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1rem;
    margin-bottom: 12px;
    transition: border-color 0.2s;
}
.movie-card:hover { border-color: #e8c87a; }
.movie-title { font-size: 16px; font-weight: 500; color: #f0eee8; margin-bottom: 4px; }
.movie-meta { font-size: 13px; color: rgba(240,238,232,0.5); margin-bottom: 6px; }
.movie-reason { font-size: 13px; color: rgba(240,238,232,0.6); font-style: italic; }
.rating-badge {
    display: inline-block;
    background: rgba(232,200,122,0.15);
    color: #e8c87a;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 12px;
    font-weight: 500;
    margin-left: 8px;
}
.hero-title {
    font-family: 'DM Serif Display', serif;
    font-size: 42px;
    font-weight: 400;
    line-height: 1.1;
    margin-bottom: 6px;
}
.hero-sub { color: rgba(240,238,232,0.5); font-size: 15px; margin-bottom: 2rem; }
.ai-box {
    background: rgba(232,200,122,0.06);
    border-left: 3px solid #e8c87a;
    border-radius: 8px;
    padding: 1rem 1.25rem;
    margin-bottom: 1.5rem;
    font-size: 14px;
    color: rgba(240,238,232,0.7);
}
</style>
""", unsafe_allow_html=True)

# ── Header ──────────────────────────────────────────────
st.markdown('<div class="hero-title">Movie <em style="color:#e8c87a">Night</em> 🎬</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Describe your mood — Claude will find your next watch.</div>', unsafe_allow_html=True)

# ── API Key ──────────────────────────────────────────────
api_key = st.text_input("Anthropic API Key", type="password", placeholder="sk-ant-...")
if not api_key:
    st.info("Enter your Anthropic API key to get started. Get one at [console.anthropic.com](https://console.anthropic.com).")
    st.stop()

# ── Inputs ───────────────────────────────────────────────
mood = st.text_input("What are you in the mood for?", placeholder="e.g. something dark and psychological, a cozy feel-good film…")

genres = ["Action", "Comedy", "Drama", "Sci-Fi", "Horror", "Thriller", "Romance", "Animation", "Documentary"]
selected = st.multiselect("Genres", genres, default=["Action"])

col1, col2 = st.columns([3, 1])
with col2:
    count = st.selectbox("How many?", [4, 6, 8], index=1)

find = st.button("🎬 Find Movies", use_container_width=True, type="primary")

# ── Recommendation logic ─────────────────────────────────
def get_movies(api_key, mood, genres, count):
    genre_str = ", ".join(genres) if genres else "any"
    prompt = f"""Recommend {count} movies{f' for someone who wants: "{mood}"' if mood else ''} in these genres: {genre_str}.

Respond ONLY with a valid JSON array of {count} objects. No preamble, no markdown, no code fences. Just raw JSON.
Each object must have exactly: {{"title": string, "year": number, "genre": string, "rating": number (1-10), "reason": string (max 18 words, why they'll love it), "emoji": string (one relevant emoji)}}"""

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = msg.content[0].text.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)

# ── Results ──────────────────────────────────────────────
if find or ("movies" in st.session_state and not find):
    if find:
        with st.spinner("Picking the best films for you…"):
            try:
                st.session_state.movies = get_movies(api_key, mood, selected, count)
                st.session_state.mood = mood
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                st.stop()

    movies = st.session_state.get("movies", [])
    mood_used = st.session_state.get("mood", "")

    if mood_used:
        st.markdown(f'<div class="ai-box">✦ <strong style="color:#e8c87a">AI pick</strong> — Based on "<em>{mood_used}</em>", here are {len(movies)} films handpicked for you.</div>', unsafe_allow_html=True)

    st.markdown(f"<p style='font-size:11px;color:rgba(240,238,232,0.35);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:1rem;'>Recommended for you</p>", unsafe_allow_html=True)

    cols = st.columns(2)
    for i, m in enumerate(movies):
        stars = "★" * round(m["rating"] / 2) + "☆" * (5 - round(m["rating"] / 2))
        with cols[i % 2]:
            st.markdown(f"""
            <div class="movie-card">
                <div style="font-size:36px;margin-bottom:8px;">{m.get("emoji","🎬")}</div>
                <div class="movie-title">{m["title"]} <span class="rating-badge">{float(m["rating"]):.1f}</span></div>
                <div class="movie-meta">{m["year"]} · {m["genre"]} · <span style="color:#e8c87a">{stars}</span></div>
                <div class="movie-reason">{m["reason"]}</div>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    if st.button("🔄 Refresh picks", use_container_width=False):
        with st.spinner("Finding new picks…"):
            try:
                st.session_state.movies = get_movies(api_key, mood, selected, count)
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")
