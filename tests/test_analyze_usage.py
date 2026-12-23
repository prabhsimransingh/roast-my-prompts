"""Tests on made-up logs. Run: python3 -m unittest discover tests"""
import copy
import datetime as dt
import html
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "roast-my-prompts")
SCRIPT = os.path.join(ROOT, "scripts", "analyze_usage.py")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import analyze_usage as au  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)


def stamp(minutes_ago):
    return (NOW - dt.timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")


def user(text, ago, origin="human", **extra):
    o = dict(type="user", timestamp=stamp(ago), cwd="/work/demo", uuid=f"{text}{ago}", message=dict(role="user", content=text))
    if origin:
        o["origin"] = dict(kind=origin)
    return dict(o, **extra)


def reply(mid, ago, model="claude-opus-5-6", out=100, inp=0, read=0, w1h=0, w5m=0, tools=()):
    content = [dict(type="tool_use", id=f"{mid}-{i}", name=n, input={}) for i, n in enumerate(tools)] or [dict(type="text", text="ok")]
    return dict(type="assistant", timestamp=stamp(ago), cwd="/work/demo", message=dict(
        id=mid, model=model, content=content, usage=dict(
            input_tokens=inp, output_tokens=out, cache_read_input_tokens=read, cache_creation_input_tokens=w1h + w5m,
            cache_creation=dict(ephemeral_1h_input_tokens=w1h, ephemeral_5m_input_tokens=w5m))))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projects")
        self.prices = au.load_prices(au.PRICES)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rows, name="s1", sub=False):
        d = os.path.join(self.root, "demo", *(["s1", "subagents"] if sub else []))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + ".jsonl"), "w") as f:
            f.write("\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows))

    def run_it(self):
        until = dt.datetime.now().astimezone()
        return au.analyze(self.root, until - dt.timedelta(days=7), until, self.prices)


class Counting(Base):
    def test_message_split_over_lines_is_counted_once(self):
        self.write([user("build the page", 9), reply("a", 8, out=500, tools=["Bash"]), reply("a", 8, out=500, tools=["Bash"])])
        r = self.run_it()
        self.assertEqual((r["totals"]["model_calls"], r["totals"]["tool_calls"]), (1, 1))
        self.assertEqual(r["models"]["claude-opus-5-6"]["output_tokens"], 500)

    def test_forked_history_is_counted_once(self):
        rows = [user("build the page", 9), reply("a", 8, out=500)]
        self.write(rows)
        self.write(rows, name="s2")
        r = self.run_it()
        self.assertEqual((r["totals"]["prompts"], r["totals"]["model_calls"]), (1, 1))

    def test_only_typed_messages_count_as_prompts(self):
        self.write([user("hello there friend", 20), reply("a", 19),
                    user("<task-notification>x</task-notification>", 18, origin="task-notification"),
                    user("peer note", 17, origin="peer"), user("meta", 16, origin=None, isMeta=True),
                    user("summary", 15, origin=None, isCompactSummary=True),
                    user("<scheduled-task name='x'>go</scheduled-task>", 14, origin=None), reply("b", 13)])
        r = self.run_it()
        self.assertEqual(r["totals"]["prompts"], 1)
        self.assertGreater(r["started_by"]["scheduled"], 0)

    def test_older_logs_without_origin(self):
        self.write([user("please fix the login page", 5, origin=None), reply("a", 4)])
        self.assertEqual(self.run_it()["totals"]["prompts"], 1)

    def test_bad_lines_and_old_entries_are_skipped(self):
        self.write(["{not json", user("ancient", 60 * 24 * 30), reply("old", 60 * 24 * 30), user("new one", 5), reply("a", 4)])
        r = self.run_it()
        self.assertEqual((r["totals"]["prompts"], r["totals"]["model_calls"], r["notes"]["unreadable_lines"]), (1, 1, 1))

    def test_no_activity(self):
        os.makedirs(self.root)
        self.assertIsNone(self.run_it())


class Costs(Base):
    def test_price_arithmetic(self):
        self.write([user("x y z", 5), reply("a", 4, inp=1_000_000, out=1_000_000, read=1_000_000, w1h=1_000_000, w5m=1_000_000)])
        self.assertAlmostEqual(self.run_it()["totals"]["api_equivalent_usd"], 4 + 20 + 0.2 + 8 + 5, places=2)

    def test_long_prompt_tier(self):
        call = dict(model="claude-haiku-5-5", input=0, output=0, read=200_000, write5m=0, write1h=0)
        self.assertAlmostEqual(au.cost_of(call, self.prices)[0], 0.2 * 0.05)
        call["read"] = 90_000
        self.assertAlmostEqual(au.cost_of(call, self.prices)[0], 0.09 * 0.01)

    def test_unlisted_model_is_estimated_and_flagged(self):
        self.write([user("x y z", 5), reply("a", 4, model="claude-opus-4-1"), reply("b", 3, model="mystery")])
        self.assertEqual(self.run_it()["notes"]["estimated_prices_for"], ["claude-opus-4-1", "mystery"])

    def test_cold_cache_only_after_expiry(self):
        def rows(gap):
            return [user("start this work", 300), reply("a", 299, w1h=100_000), user("carry on now", 299 - gap), reply("b", 299 - gap, w1h=100_000)]
        self.write(rows(120))
        self.assertEqual(self.run_it()["opportunities"]["cold_cache"]["restarts"], 1)
        self.write(rows(30))
        self.assertEqual(self.run_it()["opportunities"]["cold_cache"]["restarts"], 0)

    def test_model_switch(self):
        self.write([user("start this work", 30), reply("a", 29, w1h=100_000), reply("b", 20, model="claude-sonnet-5-6", w1h=100_000)])
        self.assertEqual(self.run_it()["opportunities"]["model_switches"]["count"], 1)

    def test_light_request_on_premium(self):
        self.write([user("what time zone is this", 30), reply("a", 29, out=100), user("write the module", 20),
                    reply("b", 19, out=100, tools=["Edit"]), user("another quick question", 10), reply("c", 9, model="claude-sonnet-5-6")])
        self.assertEqual(self.run_it()["opportunities"]["light_turns_on_premium"]["count"], 1)

    def test_limit_windows(self):
        self.write([user("start this work", 900), reply("a", 899), reply("b", 700), reply("c", 500), reply("d", 499, out=9000)])
        w = self.run_it()["heaviest_windows"]
        self.assertEqual((len(w), w[0]["top_chat_pct"]), (2, 100.0))

    def test_session_outcomes(self):
        def tool(mid, ago, name, args):
            return dict(type="assistant", timestamp=stamp(ago), cwd="/work/demo", message=dict(
                id=mid, model="claude-sonnet-5-6", content=[dict(type="tool_use", id=mid + "t", name=name, input=args)],
                usage=dict(input_tokens=1, output_tokens=5, cache_read_input_tokens=0, cache_creation_input_tokens=0, cache_creation={})))
        self.write([user("draft the notes now", 20), tool("m1", 19, "Write", dict(file_path="/x/a.md")),
                    tool("m2", 18, "mcp__56__outlook_create_draft", {}), tool("m3", 17, "mcp__56__outlook_send_mail", {})], name="s1")
        self.write([user("another chat here", 30), tool("o1", 29, "Read", {})], name="s2")
        until = dt.datetime.now().astimezone()
        r = au.analyze(self.root, until - dt.timedelta(days=7), until, self.prices, only_sid="s1")
        s = r["session"]
        self.assertEqual((s["outcomes"]["files_changed"], s["outcomes"]["drafts_created"], s["outcomes"]["messages_sent"]), (1, 1, 1))
        self.assertEqual(s["prompts"], 1)
        os.utime(os.path.join(self.root, "demo", "s1.jsonl"), (1, 1))
        self.assertEqual(au.current_session(self.root), "s2")

    def test_subagents_are_separate(self):
        self.write([user("research this topic", 10), reply("a", 9)])
        self.write([user("do the search", 8, origin=None), reply("b", 7)], name="agent-1", sub=True)
        r = self.run_it()
        self.assertEqual(r["totals"]["prompts"], 1)
        self.assertEqual(r["started_by"], {"human": 50.0, "subagents": 50.0})


class Prompts(Base):
    def test_groups(self):
        texts = ["yes", "do something", "open src/app.py", "still not working at all", "no worries all good", "no, not that one please thanks"]
        rows = [user(t, 50 - i) for i, t in enumerate(texts)] + [reply("a", 1)]
        self.write(rows)
        s = self.run_it()["_samples"]
        self.assertEqual(s["short"], ["do something", "still not working at all"])
        self.assertEqual(s["corrections"], ["still not working at all", "no, not that one please thanks"])


class Report(Base):
    def test_page_escapes_text_and_includes_advice(self):
        import report
        self.write([dict(type="custom-title", customTitle="<script>x</script>"), user("build the page now", 9), reply("a", 8, tools=["mcp__web__open"])])
        r = self.run_it()
        self.assertEqual(sum(map(sum, r["time"]["grid"].values())), 1)
        page = report.build(r, dict(headline="Use <b>shorter</b> chats", automate=[dict(task="Status", use="Scheduled task", why="Daily")]))
        self.assertNotIn("<script>x", page)
        self.assertIn("&lt;b&gt;shorter", page)
        self.assertIn("Scheduled task", page)
        r["achieved"] = dict(prompts=1, chats=1, usd=0.1, outcomes=au.tally([]), top=[])
        self.assertIn("Last 24 hours", report.build(r))
        self.assertIn("When you work", report.build(r))

    def test_similar_requests_are_grouped(self):
        self.write([user(t, 9 - i) for i, t in enumerate(["what is left", "whats left", "ok what is left now"])] + [reply("a", 1)])
        self.assertEqual(self.run_it()["prompts"]["repeated_requests"], 1)

    def test_level_rises_with_features(self):
        self.write([user("hello there friend", 5), reply("a", 4)])
        self.assertEqual(self.run_it()["level"]["name"], "Getting started")


class Outcomes(unittest.TestCase):
    def test_plan_steps_ticked_off_later_are_counted(self):
        plan = "mcp__ccd_turn__update_plan"
        items = [dict(content="a", status="in_progress"), dict(content="b", status="pending"), dict(content="c", status="pending")]
        uses = [(plan, dict(items=items), "f"), (plan, dict(advance=True), "f"), (plan, dict(done=[2]), "f"),
                ("TodoWrite", dict(todos=[dict(content="x", status="completed")]), "g"), ("TaskUpdate", dict(taskId="1", status="completed"), "h")]
        self.assertEqual(au.tally(uses)["steps_done"], 4)

    def test_commits(self):
        uses = [("Bash", dict(command=c), "f") for c in ("git commit -m x", "cd a && git -c user.name=x commit -q", "git log", "echo commit")]
        self.assertEqual(au.tally(uses)["commits"], 2)

    def test_connector_ids_are_hidden(self):
        self.assertEqual(au.pretty_tool("mcp__56edd86c__outlook_email_search"), "outlook_email_search")


class Roast(Base):
    def test_every_joke_has_a_fix(self):
        self.write([user("do something", 9 - i) for i in range(5)] + [reply("a", 1)])
        lines = self.run_it()["roast"]
        self.assertTrue(1 <= len(lines) <= 3 and all(x["line"] and x["fix"] for x in lines))
        self.assertIn("mind reader", lines[0]["line"])

    def test_good_habits_get_a_compliment(self):
        self.write([user("Add a loading state to src/cart.tsx and keep the layout", 9), reply("a", 8, model="claude-sonnet-5-6", tools=["Edit"])])
        self.assertIn("annoyingly good", self.run_it()["roast"][0]["line"])


class Snapshots(Base):
    def test_last_skips_today_and_other_lengths(self):
        def save(name, days, end):
            with open(os.path.join(self.tmp.name, name), "w") as f:
                json.dump(dict(period=dict(days=days, end=end)), f)
        save("2026-01-01.json", 30, "2026-01-01")
        save("2026-01-09.json", 7, "2026-01-09")
        save("2026-01-10.json", 30, "2026-01-10")
        found = au.latest_snapshot(self.tmp.name, dict(days=30, end="2026-01-10"))
        self.assertTrue(found.endswith("2026-01-01.json"))


class CommandLine(Base):
    def test_demo_and_card_need_no_logs(self):
        page, svg = os.path.join(self.tmp.name, "d.html"), os.path.join(self.tmp.name, "c.svg")
        out = self.cli("--demo", "--html", page, "--card", svg)
        self.assertEqual(out.returncode, 0, out.stderr)
        with open(svg, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("The ", text)
        self.assertNotIn("Checkout", text)

    def test_redacted_page_leaves_out_coaching_notes(self):
        self.write([dict(type="custom-title", customTitle="Secret title"), user("my secret plan is here", 5), reply("a", 4)])
        note, page = os.path.join(self.tmp.name, "n.json"), os.path.join(self.tmp.name, "p.html")
        with open(note, "w") as f:
            json.dump(dict(headline="quoted secret"), f)
        self.cli("--redact", "--html", page, "--advice", note)
        with open(page, encoding="utf-8") as f:
            self.assertNotIn("ecret", f.read())

    def cli(self, *args):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=self.tmp.name)
        return subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True)

    def test_private_text_stays_out_by_default(self):
        self.write([dict(type="custom-title", customTitle="Secret title"), user("my secret plan is here", 5), reply("a", 4)])
        out = self.cli("--json", os.path.join(self.tmp.name, "r.json"), "--save", "--redact", "--samples", "5")
        saved = [os.path.join(self.tmp.name, "roast-my-prompts", f) for f in os.listdir(os.path.join(self.tmp.name, "roast-my-prompts"))]
        text = out.stdout
        for path in saved + [os.path.join(self.tmp.name, "r.json")]:
            with open(path) as f:
                text += f.read()
        self.assertNotIn("ecret", text)
        self.assertNotIn("secret plan", self.cli().stdout)
        self.assertIn("secret plan", self.cli("--samples", "5").stdout)

    def test_compare(self):
        self.write([user("hello there friend", 5), reply("a", 4)])
        self.assertIn("No earlier snapshot", self.cli("--compare", "last").stdout)
        self.cli("--save")
        self.assertIn("nothing to compare yet", self.cli("--compare", "last").stdout)
        folder = os.path.join(self.tmp.name, "roast-my-prompts")
        path = os.path.join(folder, os.listdir(folder)[0])
        with open(path) as f:
            old = json.load(f)
        old["period"]["end"] = "2020-01-01"
        with open(path, "w") as f:
            json.dump(old, f)
        self.assertIn("Change since 2020-01-01", self.cli("--compare", "last").stdout)
        self.assertIn("## The rematch (since 2020-01-01)", self.cli("--compare", "last").stdout)

    def test_missing_logs(self):
        r = self.cli("--root", "/nope")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("No session logs", r.stderr)

    def test_demo_shows_a_rematch(self):
        page = os.path.join(self.tmp.name, "demo.html")
        out = self.cli("--demo", "--html", page)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("## The rematch", out.stdout)
        with open(page, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("<h2>The rematch</h2>", text)
        self.assertIn("<b>worse</b>", text)
        self.assertIn("<b>better</b>", text)


def snap(end="2026-01-10", days=7, eff=5, long=20, cold=5, short=10, corr=4):
    """A minimal snapshot with the fields the rematch reads."""
    return dict(period=dict(days=days, end=end, start="2026-01-03"),
                level=dict(efficiency=dict(score=eff)),
                context=dict(bands={"200-500K": dict(cost_share_pct=0), "over 500K": dict(cost_share_pct=long)}),
                opportunities=dict(cold_cache=dict(cost_share_pct=cold)),
                prompts=dict(short_pct=short, corrections_pct=corr))


class Rematch(Base):
    def words(self, rm):
        return {x["label"]: x["word"] for x in rm["rows"]}

    def test_better_and_worse_follow_the_right_direction(self):
        now = snap(end="2026-02-01", eff=6, long=20, cold=5, short=8, corr=4)
        old = snap(eff=4, long=30, cold=5.5, short=10, corr=1)
        rm = au.rematch(old, now)
        self.assertEqual(self.words(rm), {
            "Efficiency score": "better",  # higher is better
            "Share of usage in chats over 200K tokens": "better",  # lower is better
            "Share of usage spent reloading chats after breaks": "same",  # under 1 point
            "Share of very short prompts": "better",
            "Share of corrections": "worse",  # 1% to 4%
        })
        self.assertEqual(rm["since"], "2026-01-10")
        self.assertIn("Mostly good news", rm["summary"])
        self.assertEqual(self.words(au.rematch(snap(eff=5), snap(end="2026-02-01", eff=3))), {
            "Efficiency score": "worse", "Share of usage in chats over 200K tokens": "same",
            "Share of usage spent reloading chats after breaks": "same", "Share of very short prompts": "same",
            "Share of corrections": "same"})

    def test_missing_field_in_an_old_snapshot_is_skipped(self):
        old = snap()
        del old["opportunities"], old["context"]
        rm = au.rematch(old, snap(end="2026-02-01", eff=6, short=8, corr=2))
        self.assertEqual([x["label"] for x in rm["rows"]], ["Efficiency score", "Share of very short prompts", "Share of corrections"])
        del old["prompts"]
        self.assertIsNone(au.rematch(old, snap(end="2026-02-01")))  # too few rows left to compare
        self.assertIsNone(au.rematch({"period": {}}, snap(end="2026-02-01")))

    def test_report_builds_with_an_old_snapshot_missing_fields(self):
        import report
        self.write([user("build the page now", 9), reply("a", 8)])
        r = self.run_it()
        old = dict(copy.deepcopy(r))
        old["period"] = dict(old["period"], end="2020-01-01")
        del old["opportunities"]
        rm = au.rematch(old, r)
        self.assertIsNotNone(rm)
        self.assertIn("The rematch", report.build(r, None, rm))

    def test_no_section_without_a_usable_snapshot(self):
        import report
        self.write([user("build the page now", 9), reply("a", 8)])
        r = self.run_it()
        self.assertNotIn("The rematch", report.build(r))
        self.assertIsNone(au.rematch(snap(end="2026-01-10"), snap(end="2026-01-10")))  # same day
        self.assertIsNone(au.rematch(snap(days=30), snap(end="2026-02-01")))  # different length
        self.assertIsNone(au.rematch({}, snap(end="2026-02-01")))

    def test_caption_and_links_carry_no_chat_titles_or_prompts(self):
        import re
        import report
        self.write([dict(type="custom-title", customTitle="Secret chat title"), user("my secret plan is here", 9), reply("a", 8)])
        r = self.run_it()
        page = report.build(r)
        self.assertNotIn("ecret", page)
        caption = html.unescape(re.search(r'<p class="caption" id="caption">(.*?)</p>', page).group(1))
        self.assertIn(r["style"]["name"], caption)
        self.assertIn(r["roast"][0]["line"], caption)
        self.assertIn(report.REPO, caption)
        self.assertIn('data-select="caption"', page)

    def test_feedback_links_carry_no_user_data(self):
        import re
        import report
        self.write([dict(type="custom-title", customTitle="Secret chat title"), user("my secret plan is here", 9), reply("a", 8)])
        page = report.build(self.run_it())
        hrefs = re.findall(r'href="([^"]*)"', page)
        self.assertEqual(sorted(hrefs), sorted([report.JOKE_URL, report.BUG_URL]))
        self.assertEqual(report.JOKE_URL, "https://github.com/prabhsimransingh/roast-my-prompts/issues/new?template=joke.yml")
        self.assertEqual(report.BUG_URL, "https://github.com/prabhsimransingh/roast-my-prompts/issues/new?template=bug.yml")
        # Nothing else on the page points at a host, so opening it makes no requests of its own.
        # (The SVG namespace id is not a request.)
        urls = set(re.findall(r"https?://[^\"'\s<]+", page)) - {"http://www.w3.org/2000/svg"}
        self.assertEqual(urls, {report.REPO, report.JOKE_URL, report.BUG_URL})
        self.assertNotRegex(page, r"<[^>]*\bsrc\s*=")  # no images or scripts loaded from elsewhere
        self.assertNotIn("<link", page)


if __name__ == "__main__":
    unittest.main()
