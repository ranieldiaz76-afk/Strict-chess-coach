import io
import json
import os
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

from flask import Flask, request, render_template_string, jsonify

try:
    import chess
    import chess.pgn
    import chess.engine
except ImportError:
    chess = None

app = Flask(__name__)
USER_AGENT = "StrictChessCoach/1.0 (personal chess training app)"
API = "https://api.chess.com/pub"

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#101318"><meta name="description" content="A strict personal chess coach for reviewing Chess.com games and building disciplined training habits."><link rel="manifest" href="/static/manifest.json"><link rel="apple-touch-icon" href="/static/icons/icon-192.png">
<title>Strict Chess Coach</title>
<style>
:root{color-scheme:dark;--bg:#101318;--panel:#1a2029;--line:#303947;--text:#f3f5f7;--muted:#aab4c1;--accent:#d7f36b;--red:#ff7777}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1050px;margin:auto;padding:28px 18px 60px}.top{display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:clamp(2rem,5vw,3.2rem);line-height:1.05;margin:10px 0}h2{margin-top:0}.tag{color:var(--accent);font-weight:800;letter-spacing:.12em;font-size:.78rem}
.sub{color:var(--muted);max-width:700px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px;margin:18px 0}
form{display:flex;gap:10px;flex-wrap:wrap}input,select,button{font:inherit;border-radius:10px;padding:12px 14px;border:1px solid var(--line)}
input,select{background:#0e1218;color:var(--text);min-width:0}input{flex:1;min-width:220px}button{background:var(--accent);color:#171b0e;font-weight:800;cursor:pointer;border:0}button:disabled{opacity:.5;cursor:not-allowed}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.metric{background:#11161d;border:1px solid var(--line);padding:16px;border-radius:12px}.metric b{display:block;font-size:1.8rem}.muted{color:var(--muted)}.danger{color:var(--red)}.good{color:var(--accent)}
ul{padding-left:22px}.coach{border-left:4px solid var(--accent);padding:12px 16px;background:#11161d;border-radius:0 10px 10px 0}
.small{font-size:.88rem}.bar{height:9px;background:#303947;border-radius:99px;overflow:hidden}.bar span{display:block;height:100%;background:var(--accent)}
.error{color:#ff9999}.hidden{display:none}.pill{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:4px 9px;font-size:.8rem;color:var(--muted);margin:3px}
details{border-top:1px solid var(--line);padding:12px 0}summary{cursor:pointer;font-weight:700}
footer{color:var(--muted);font-size:.85rem;margin-top:30px}
</style>
</head>
<body><main>
<div class="top"><div><div class="tag">NO EXCUSES. JUST IMPROVEMENT.</div><h1>Strict Chess Coach</h1><p class="sub">Your games. Your patterns. A coach that does not let you dodge the work.</p></div><div class="pill">DISCIPLINE MODE: ON</div></div>
<section class="panel">
<h2>Connect your Chess.com username</h2>
<p class="muted">Uses Chess.com's public player/game archive endpoints. No password, login cookie, or API key required. Your account must have publicly accessible games.</p>
<form method="post"><input name="username" placeholder="Chess.com username" value="{{ username or '' }}" required pattern="[A-Za-z0-9_-]+" maxlength="50"><select name="time_class"><option value="all" {% if time_class=='all' %}selected{% endif %}>All time controls</option><option value="rapid" {% if time_class=='rapid' %}selected{% endif %}>Rapid</option><option value="blitz" {% if time_class=='blitz' %}selected{% endif %}>Blitz</option><option value="bullet" {% if time_class=='bullet' %}selected{% endif %}>Bullet</option><option value="daily" {% if time_class=='daily' %}selected{% endif %}>Daily</option></select><button type="submit">Analyze my games</button></form>
{% if error %}<p class="error">{{ error }}</p>{% endif %}
</section>
{% if report %}
<section class="panel">
<div class="top"><div><div class="tag">PLAYER REPORT</div><h2>{{ report.username }}</h2><div class="muted">Analyzed {{ report.games_count }} recent games · {{ report.period }}</div></div><div><span class="pill">White: {{ report.white_count }}</span><span class="pill">Black: {{ report.black_count }}</span></div></div>
<div class="grid">
<div class="metric"><span class="muted">Win rate</span><b>{{ report.win_rate }}%</b><div class="bar"><span style="width:{{ report.win_rate }}%"></span></div></div>
<div class="metric"><span class="muted">Wins / draws / losses</span><b>{{ report.wins }} / {{ report.draws }} / {{ report.losses }}</b></div>
<div class="metric"><span class="muted">Most played time control</span><b style="font-size:1.35rem">{{ report.common_time }}</b></div>
<div class="metric"><span class="muted">Games with opening data</span><b>{{ report.opening_count }}</b></div>
</div>
</section>
<section class="panel"><div class="tag">COACH'S VERDICT</div><h2>What you need to hear</h2><div class="coach">{{ report.verdict }}</div><h3>Priority weaknesses</h3><ul>{% for item in report.weaknesses %}<li>{{ item }}</li>{% endfor %}</ul><h3>Evidence-based strengths</h3><ul>{% for item in report.strengths %}<li>{{ item }}</li>{% endfor %}</ul></section>
<section class="panel"><h2>Opening fit report</h2><p class="muted">This is a practical shortlist from your recorded results, not proof that an opening is objectively best. Small samples are noisy.</p>
{% if report.openings %}<div class="grid">{% for o in report.openings %}<div class="metric"><b style="font-size:1.15rem">{{ o.name }}</b><span class="muted">{{ o.color }} · {{ o.games }} games</span><p><strong>{{ o.score }}% score rate</strong> <span class="muted">(wins + half draws)</span></p><div class="bar"><span style="width:{{ o.score }}%"></span></div><p class="small">{{ o.advice }}</p></div>{% endfor %}</div>{% else %}<p>Not enough opening metadata was available. Import more games or use the PGN upload option in the project README.</p>{% endif %}
</section>
<section class="panel"><h2>Your non-negotiable training plan</h2><ol>{% for task in report.plan %}<li>{{ task }}</li>{% endfor %}</ol><div class="coach"><strong>RULE:</strong> Do not add a new opening until you complete the tactics and blunder-review work for this week. No exceptions.</div></section>
<section class="panel"><h2>Recent game review queue</h2><p class="muted">Prioritize losses and short games first. This version detects game outcomes and opening patterns; install Stockfish for move-by-move engine evaluations.</p>
{% for game in report.reviews %}<details><summary>{{ game.date }} · {{ game.white }} vs {{ game.black }} · {{ game.result }}</summary><p>{{ game.opening }}</p><p class="small muted">{{ game.time_class }} · <a href="{{ game.url }}" target="_blank" rel="noopener">Open game on Chess.com</a></p></details>{% endfor %}
</section>
{% endif %}
<footer>Private-by-design: this app requests public Chess.com data and does not ask for your password. It is a training aid, not a certified rating or engine evaluation.</footer>
</main><script>if ("serviceWorker" in navigator) { window.addEventListener("load", () => navigator.serviceWorker.register("/static/sw.js").catch(() => {})); }</script></body></html>
"""

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))

def get_games(username, time_class="all", max_games=120):
    profile = fetch_json(f"{API}/player/{username.lower()}")
    archives = fetch_json(f"{API}/player/{username.lower()}/games/archives").get("archives", [])
    games = []
    for archive_url in reversed(archives):
        month = fetch_json(archive_url)
        for game in reversed(month.get("games", [])):
            if time_class != "all" and game.get("time_class") != time_class:
                continue
            games.append(game)
            if len(games) >= max_games:
                return profile, list(reversed(games))
    return profile, list(reversed(games))

def outcome_for(game, username):
    u = username.lower()
    white = game.get("white", {})
    black = game.get("black", {})
    wname = white.get("username", "White")
    bname = black.get("username", "Black")
    wres, bres = white.get("result", ""), black.get("result", "")
    if wres == "win": result, score = "1-0", (1 if wname.lower() == u else 0)
    elif bres == "win": result, score = "0-1", (1 if bname.lower() == u else 0)
    elif wres in ("agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient", "threecheck") or bres in ("agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient", "threecheck"):
        result, score = "½-½", .5
    else:
        result, score = "unknown", None
    color = "White" if wname.lower() == u else "Black"
    won = (wres == "win" and color == "White") or (bres == "win" and color == "Black")
    lost = (wres == "win" and color == "Black") or (bres == "win" and color == "White")
    return result, color, won, lost, score

def opening_name(game):
    eco = game.get("eco", "")
    url = game.get("url", "")
    # Chess.com game metadata sometimes includes ECO URL but not a display name.
    name = game.get("opening", "")
    if name:
        return name
    slug = url.split("/")[3:] if url else []
    return f"ECO reference {eco}" if eco else "Opening not supplied by Chess.com"

def analyze(username, time_class):
    profile, games = get_games(username, time_class)
    if not games:
        raise ValueError("No public games found for that username and time control.")
    wins = draws = losses = 0
    colors = Counter()
    time_classes = Counter()
    openings = defaultdict(lambda: {"games": 0, "score": 0, "wins": 0, "draws": 0, "losses": 0})
    reviews = []
    result_counts = Counter()
    dated = []
    for g in games:
        result, color, won, lost, score = outcome_for(g, username)
        colors[color] += 1
        time_classes[g.get("time_class", "unknown")] += 1
        result_counts[result] += 1
        if won: wins += 1
        elif lost: losses += 1
        elif result == "½-½": draws += 1
        if score is not None:
            name = opening_name(g)
            key = (color, name)
            openings[key]["games"] += 1
            openings[key]["score"] += score
            openings[key]["wins"] += int(won)
            openings[key]["draws"] += int(result == "½-½")
            openings[key]["losses"] += int(lost)
        ts = g.get("end_time") or g.get("start_time") or 0
        date = datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d") if ts else "Date unknown"
        dated.append(date)
        reviews.append({"date": date, "white": g.get("white", {}).get("username", "White"),
                        "black": g.get("black", {}).get("username", "Black"), "result": result,
                        "opening": opening_name(g), "time_class": g.get("time_class", "unknown"),
                        "url": g.get("url", "#"), "loss": lost, "plies": len((g.get("pgn") or "").split())})
    total = len(games)
    win_rate = round((wins / total) * 100) if total else 0
    scored_openings = []
    for (color, name), d in openings.items():
        n = d["games"]
        scored_openings.append({"color": color, "name": name, "games": n,
            "score": round(d["score"] / n * 100), "wins": d["wins"], "losses": d["losses"],
            "advice": ("Promising sample; keep reviewing the losses." if n >= 5 and d["score"]/n >= .6 else
                       "Results are mixed; inspect typical middlegame plans." if n >= 3 else
                       "Too few games to judge. Play at least 10 before committing.")})
    scored_openings.sort(key=lambda x: (x["games"] >= 5, x["score"], x["games"]), reverse=True)
    openings_list = scored_openings[:6]
    weaknesses = []
    if losses >= total * .45:
        weaknesses.append("Your losses are frequent in this sample. Review every loss before playing another rated session.")
    if colors["White"] and colors["Black"]:
        w = sum(1 for g in games if g.get("white", {}).get("username", "").lower() == username.lower() and g.get("white", {}).get("result") == "win")
        b = sum(1 for g in games if g.get("black", {}).get("username", "").lower() == username.lower() and g.get("black", {}).get("result") == "win")
        if w / colors["White"] + .15 < b / colors["Black"]:
            weaknesses.append("Your White win rate trails your Black win rate in this sample. Review your first 10 White moves and opening plans.")
        elif b / colors["Black"] + .15 < w / colors["White"]:
            weaknesses.append("Your Black win rate trails your White win rate in this sample. Build a dependable response to 1.e4 and 1.d4.")
    if not weaknesses:
        weaknesses.append("This public game summary cannot prove tactical weaknesses. Review losses with an engine and label every missed tactic.")
    weaknesses += [
        "Do not judge an opening by win rate alone: opponent strength, color, time control, and sample size matter.",
        "For every loss, identify the first decisive mistake and write what you should have calculated before moving."
    ]
    strengths = []
    if wins > losses:
        strengths.append("You scored more wins than losses in the analyzed sample. Preserve what works, but verify it against move-level analysis.")
    if openings_list and openings_list[0]["games"] >= 5:
        strengths.append(f"Your strongest recorded opening result by score rate is {openings_list[0]['name']} as {openings_list[0]['color']} ({openings_list[0]['score']}% over {openings_list[0]['games']} games). Treat this as a candidate, not a verdict.")
    if not strengths:
        strengths.append("Your most useful strength will be the pattern you can demonstrate consistently; the next step is a larger, engine-reviewed sample.")
    verdict = f"You have {total} games in this report. Your recorded results: {wins} wins, {draws} draws, {losses} losses. This is a baseline, not an excuse. The next step is reviewing decisions, not collecting more opening names."
    reviews.sort(key=lambda x: (not x["loss"], x["plies"], x["date"]), reverse=False)
    period = f"{min(dated)} to {max(dated)}" if dated else "date range unavailable"
    plan = [
        "Before each move, run the CCT check: Checks, Captures, Threats — for both sides.",
        "Review 5 losses. Find the first major turning point and write a one-sentence lesson for each.",
        "Solve 15 tactical puzzles slowly. Say the opponent's best reply before submitting your move.",
        "Choose one White opening and one Black response from the report. Learn plans and pawn structures, not just move memorization.",
        "Play 5 focused games in one time control. No opening switching mid-session.",
        "Retest the same weakness next week. If it repeats, repeat the drill. No skipping ahead."
    ]
    return {"username": profile.get("username", username), "games_count": total, "period": period,
        "wins": wins, "draws": draws, "losses": losses, "win_rate": win_rate,
        "white_count": colors["White"], "black_count": colors["Black"],
        "common_time": time_classes.most_common(1)[0][0].title() if time_classes else "Unknown",
        "opening_count": sum(1 for g in games if g.get("eco") or g.get("opening")),
        "openings": openings_list, "weaknesses": weaknesses, "strengths": strengths,
        "verdict": verdict, "reviews": reviews[:12], "plan": plan}

@app.route("/", methods=["GET", "POST"])
def index():
    report, error = None, None
    username = ""
    time_class = "all"
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        time_class = request.form.get("time_class", "all")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,50}", username):
            error = "Enter a valid Chess.com username."
        else:
            try:
                report = analyze(username, time_class)
            except Exception as e:
                error = f"Could not analyze this account: {e}. Check the username, internet connection, and public game availability."
    return render_template_string(PAGE, report=report, error=error, username=username, time_class=time_class)

@app.route("/health")
def health():
    return jsonify({"ok": True, "chess_library_installed": chess is not None})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
