import pickle
import streamlit as st
import streamlit.components.v1 as components
import requests
import json

API_KEY = "8265bd1679663a7ea12ac168da84d2e8"
FALLBACK_POSTER = "https://via.placeholder.com/500x750?text=No+Image"


# ------------------- Fetch Movie Details -------------------
@st.cache_data(show_spinner=False)
def fetch_movie_details(movie_id):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}&append_to_response=videos"
    try:
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        data = r.json()

        poster_path = data.get("poster_path")
        poster_url = (
            "https://image.tmdb.org/t/p/w500" + poster_path
            if poster_path
            else FALLBACK_POSTER
        )

        # Get genres
        genres_list = [g["name"] for g in data.get("genres", [])]

        # Get trailer
        videos = data.get("videos", {}).get("results", [])
        trailer_url = None
        for v in videos:
            if v["site"] == "YouTube" and v["type"] == "Trailer":
                trailer_url = f"https://www.youtube.com/watch?v={v['key']}"
                break

        info = {
            "title": data.get("title", "Unknown"),
            "release_date": data.get("release_date", "N/A"),
            "vote_average": data.get("vote_average", "N/A"),
            "overview": data.get("overview", "No description available."),
            "poster": poster_url,
            "trailer": trailer_url,
            "genres": genres_list,
        }
        return poster_url, info
    except requests.RequestException:
        title = (
            movies.loc[movies["movie_id"] == movie_id, "title"].values[0]
            if movie_id in movies["movie_id"].values
            else "Unknown"
        )
        info = {
            "title": title,
            "release_date": "N/A",
            "vote_average": "N/A",
            "overview": "No description available.",
            "poster": FALLBACK_POSTER,
            "trailer": None,
            "genres": [],
        }
    return FALLBACK_POSTER, info


def get_stars(rating):
    try:
        return int(round(float(rating) / 2)) * "★"
    except:
        return "No Rating"


# ------------------- Recommendation -------------------
def recommend(movie_title):
    if movie_title not in movies["title"].values:
        st.warning(f"Movie '{movie_title}' not found!")
        return []

    idx = movies[movies["title"] == movie_title].index[0]
    distances = similarity[idx]
    movie_indices = distances.argsort()[::-1][1:31]  # 30 recommendations

    recommendations = []
    for i in movie_indices:
        movie_id = movies.iloc[i]["movie_id"]
        poster, info = fetch_movie_details(movie_id)
        recommendations.append(
            {
                "title": movies.iloc[i]["title"],
                "poster": poster,
                "id": movie_id,
                "info": info,
            }
        )
    return recommendations


# ------------------- Load Data -------------------
with open("data/movie_list.pkl", "rb") as f:
    movies = pickle.load(f)
with open("data/similarity.pkl", "rb") as f:
    similarity = pickle.load(f)

# ------------------- Streamlit UI -------------------
st.set_page_config(
    page_title="Movie Recommendation Engine", page_icon="🎬", layout="wide"
)

# Dark/Light Mode Toggle
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True


def toggle_mode():
    st.session_state["dark_mode"] = not st.session_state["dark_mode"]


st.button("Toggle Dark/Light Mode", on_click=toggle_mode)

bg_color = "#111" if st.session_state["dark_mode"] else "#fff"
text_color = "#fff" if st.session_state["dark_mode"] else "red"

st.markdown(
    f"<h1 style='text-align:center;color:{text_color};'>🎬 Movie Recommendation Engine</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    f"<p style='text-align:center;color:{text_color};'>Hover over a poster to preview trailer (muted) and click to see details!</p>",
    unsafe_allow_html=True,
)

movie_list = movies["title"].values
selected_movie = st.selectbox("Search for a movie", movie_list)

if st.button("🔍 Show Recommendations"):
    st.session_state["recommendations"] = recommend(selected_movie)

# ------------------- Render Recommendations -------------------
if "recommendations" in st.session_state and st.session_state["recommendations"]:
    recs = st.session_state["recommendations"]
    # Split into 3 rows: 10 + 10 + 10
    rows = [recs[:10], recs[10:20], recs[20:30]]
    row_titles = ["Recommended Movies", "Most Popular", "Explore More"]

    html = f"""
    <style>
    body {{ font-family:'Arial'; background:{bg_color}; color:{text_color}; margin:0; padding:0; }}
    .carousel-row {{ margin:20px 0; position:relative; }}
    .carousel-title {{ font-size:22px; margin-bottom:10px; margin-left:15px; }}
    .carousel {{ display:flex; overflow-x:hidden; gap:15px; padding:10px; scroll-behavior:smooth; }}
    .poster {{ min-width:130px; max-width:150px; cursor:pointer; opacity:0; transform:translateY(20px); animation: fadeUp 0.5s forwards; perspective:1000px; flex-shrink:0; transition: transform 0.3s, box-shadow 0.3s; position:relative; pointer-events:auto; }}
    .poster img {{ width:100%; height:auto; border-radius:12px; display:block; pointer-events:auto; }}
    .poster iframe {{ width:100%; height:100%; position:absolute; top:0; left:0; border:none; border-radius:12px; display:none; pointer-events:none; }}
    .poster:hover {{ transform: scale(1.15) rotateY(5deg); z-index:5; }}
    .poster:hover img {{ box-shadow:0 25px 50px rgba(255,255,255,0.8); }}
    .poster-title {{ text-align:center; margin-top:8px; font-weight:bold; font-size:14px; }}
    .genre-badge {{ display:inline-block; background:#e50914; color:white; padding:2px 6px; border-radius:6px; font-size:10px; margin:2px; }}
    @keyframes fadeUp {{ to {{ opacity:1; transform:translateY(0); }} }}

    .arrow-left, .arrow-right {{ position:absolute; top:50%; transform:translateY(-50%); font-size:35px; color:white; cursor:pointer; user-select:none; opacity:0.7; z-index:10; transition:0.3s; }}
    .arrow-left:hover, .arrow-right:hover {{ opacity:1; }}
    .arrow-left {{ left:5px; }} .arrow-right {{ right:5px; }}

    .modal {{ display:none; position:fixed; top:0; left:0; width:100%; height:100%;
             background: rgba(0,0,0,0.85); backdrop-filter: blur(10px);
             justify-content:center; align-items:center; z-index:9999; opacity:0; transition: opacity 0.3s ease; }}
    .modal.show {{ display:flex; opacity:1; }}

    .modal-content {{ background:{bg_color}; padding:25px; border-radius:15px; max-width:800px; width:90%; color:{text_color}; position:relative;
                     transform: scale(0.9); transition: transform 0.3s ease, opacity 0.3s ease; display:flex; flex-direction:column; }}
    .modal.show .modal-content {{ transform: scale(1); }}

    .modal-top {{ display:flex; align-items:flex-start; }}
    .modal-top img {{ float:left; max-width:220px; margin-right:20px; border-radius:12px; }}
    .modal-top-content {{ flex:1; }}
    .modal-buttons {{ margin-top:15px; display:flex; gap:10px; flex-wrap:wrap; }}
    .modal-buttons button {{ padding:8px 15px; border:none; border-radius:8px; cursor:pointer; font-weight:bold; background:#e50914; color:white; transition:0.3s; }}
    .modal-buttons button:hover {{ background:#f6121d; }}
    .close-btn {{ position:absolute; top:10px; right:15px; font-size:28px; cursor:pointer; }}
    .arrow-btn {{ position:absolute; top:50%; transform:translateY(-50%); font-size:40px; color:white; cursor:pointer; user-select:none; opacity:0.7; transition:0.3s; }}
    .arrow-btn:hover {{ opacity:1; }}
    .arrow-left {{ left:5px; }} .arrow-right {{ right:5px; }}

    @media(max-width:800px) {{ .modal-top {{ flex-direction:column; align-items:center; }} .modal-top img {{ margin:0 0 15px 0; }} }}
    </style>
    """

    # Build carousel rows
    for i, row_movies in enumerate(rows):
        title = row_titles[i]
        html += f'<div class="carousel-row">'
        if title:
            html += f'<div class="carousel-title">{title}</div>'
        html += (
            f'<div class="arrow-left" onclick="scrollLeft(\'row{i}\')">&#10094;</div>'
        )
        html += (
            f'<div class="arrow-right" onclick="scrollRight(\'row{i}\')">&#10095;</div>'
        )
        html += f'<div class="carousel" id="row{i}">'
        for j, movie in enumerate(row_movies):
            delay = j * 0.1
            genres_html = "".join(
                [
                    f'<span class="genre-badge">{g}</span>'
                    for g in movie["info"]["genres"]
                ]
            )
            stars = get_stars(movie["info"]["vote_average"])
            html += f"""
            <div class="poster" style="animation-delay:{delay}s;" 
                onmouseenter="showPreview('{movie['id']}', this)" 
                onmouseleave="hidePreview('{movie['id']}', this)" 
                onclick="openModal('{movie['id']}')">
                <img src="{movie['poster']}">
                <iframe id="preview-{movie['id']}"></iframe>
                <div class="poster-title">{movie['title']}<br>{stars}</div>
                <div>{genres_html}</div>
            </div>
            """
        html += "</div></div>"

    # Modal HTML
    html += """
    <div id="movieModal" class="modal" tabindex="0">
        <div class="modal-content">
            <span class="close-btn" onclick="closeModal()">&times;</span>
            <div class="arrow-btn arrow-left" onclick="prevMovie()">&#10094;</div>
            <div class="arrow-btn arrow-right" onclick="nextMovie()">&#10095;</div>
            <div class="modal-top">
                <img id="modalPoster">
                <div class="modal-top-content">
                    <h2 id="modalTitle"></h2>
                    <p><strong>Release:</strong> <span id="modalDate"></span></p>
                    <p><strong>Rating:</strong> <span id="modalRating"></span> ⭐</p>
                    <div id="modalGenres"></div>
                    <h3>Overview</h3>
                    <p id="modalOverview"></p>
                    <div class="modal-buttons">
                        <button id="trailerBtn" onclick="openTrailer()">Watch Trailer</button>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """

    # JS
    html += """
    <script>
    const movieData = {};
    const movieOrder = [];
    """

    for movie in recs:
        info_json = json.dumps(movie["info"], ensure_ascii=False).replace("</", "<\\/")
        html += f"movieData['{movie['id']}']={info_json}; movieOrder.push('{movie['id']}');\n"

    html += """
    let currentIndex=0;
    function openModal(id){
        currentIndex=movieOrder.indexOf(id); 
        updateModal(id); 
        const modal=document.getElementById('movieModal'); 
        modal.classList.add('show'); 
        modal.focus();
    }
    function updateModal(id){
        const m=movieData[id];
        document.getElementById('modalPoster').src=m.poster;
        document.getElementById('modalTitle').innerText=m.title;
        document.getElementById('modalDate').innerText=m.release_date;
        document.getElementById('modalRating').innerText=m.vote_average;
        document.getElementById('modalOverview').innerText=m.overview;
        document.getElementById('modalGenres').innerHTML = m.genres.map(g=>`<span class="genre-badge">${g}</span>`).join('');
        document.getElementById('trailerBtn').style.display=m.trailer?'inline-block':'none';
    }
    function closeModal(){ document.getElementById('movieModal').classList.remove('show'); }
    function prevMovie(){ currentIndex=(currentIndex-1+movieOrder.length)%movieOrder.length; updateModal(movieOrder[currentIndex]); }
    function nextMovie(){ currentIndex=(currentIndex+1)%movieOrder.length; updateModal(movieOrder[currentIndex]); }
    function openTrailer(){ const m=movieData[movieOrder[currentIndex]]; if(m.trailer) window.open(m.trailer,'_blank'); }

    const modalEl=document.getElementById('movieModal');
    modalEl.onclick=e=>{if(e.target===modalEl) closeModal();};
    document.addEventListener('keydown', e=>{ if(!modalEl.classList.contains('show')) return;
        if(e.key==='ArrowRight') nextMovie(); else if(e.key==='ArrowLeft') prevMovie(); else if(e.key==='Escape') closeModal();
    });

    function showPreview(id, el){
        const iframe = el.querySelector('#preview-'+id);
        const trailer = movieData[id].trailer;
        if(trailer){
            const videoId = trailer.split('v=')[1].split('&')[0];
            const embedUrl = 'https://www.youtube.com/embed/' + videoId + '?autoplay=1&mute=1&controls=0&loop=1&playlist=' + videoId;
            iframe.src = embedUrl;
            iframe.style.display = 'block';
            el.querySelector('img').style.opacity = 0;
        }
    }

    function hidePreview(id, el){
        const iframe = el.querySelector('#preview-'+id);
        iframe.src = '';
        iframe.style.display = 'none';
        el.querySelector('img').style.opacity = 1;
    }

    const rowIntervals = [];
    const totalRows = 3;
    for(let i=0;i<totalRows;i++){
        const row=document.getElementById('row'+i);
        rowIntervals[i]=setInterval(()=>{
            row.scrollBy({ left:0.5, behavior:'smooth' });
            if(row.scrollLeft >= row.scrollWidth - row.clientWidth) row.scrollLeft=0;
        },20);
        row.addEventListener('mouseenter',()=>clearInterval(rowIntervals[i]));
        row.addEventListener('mouseleave',()=>{
            rowIntervals[i]=setInterval(()=>{
                row.scrollBy({ left:0.5, behavior:'smooth' });
                if(row.scrollLeft >= row.scrollWidth - row.clientWidth) row.scrollLeft=0;
            },20);
        });
    }

    function scrollLeft(id){ const row=document.getElementById(id); row.scrollBy({left:-300, behavior:'smooth'}); }
    function scrollRight(id){ const row=document.getElementById(id); row.scrollBy({left:300, behavior:'smooth'}); }
    </script>
    """

    components.html(html, height=1000, scrolling=True)
