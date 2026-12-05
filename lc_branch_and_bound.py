"""
Least Cost (LC) Branch & Bound  -  Manim Community Edition animation
Example: 4-city Travelling Salesman Problem (same numbers as the report).

Run (quick preview):   manim -pql lc_branch_and_bound.py LCBranchAndBound
Run (high quality):    manim -pqh lc_branch_and_bound.py LCBranchAndBound
"""
from manim import *

# ----------------------------------------------------------------------
# 1. PROBLEM DATA  (must match Section 5 of the report)
# ----------------------------------------------------------------------
INF = "∞"
COST = [[INF, 10, 15, 20],
        [10, INF, 35, 25],
        [15, 35, INF, 30],
        [20, 25, 30, INF]]
REDUCED = [[INF, 0, 0, 0],
           [0, INF, 20, 5],
           [0, 20, INF, 5],
           [0, 5, 5, INF]]
ROW_MINIMA, COL_MINIMA = 55, 15          # 10+10+15+20 and 0+0+5+10
ROOT_BOUND = ROW_MINIMA + COL_MINIMA     # 70

# node name -> (screen position, parent, bound)
# "1-2-4" means the tour starts 1 -> 2 -> 4
TREE = {
    "1":       ((-2.2,  2.4), None,    70),
    "1-2":     ((-5.0,  0.8), "1",     80),
    "1-3":     ((-2.2,  0.8), "1",     80),
    "1-4":     (( 0.6,  0.8), "1",     75),
    "1-2-3":   ((-6.0, -0.8), "1-2",   95),
    "1-2-4":   ((-4.0, -0.8), "1-2",   80),
    "1-4-2":   ((-0.4, -0.8), "1-4",   95),
    "1-4-3":   (( 1.6, -0.8), "1-4",   95),
    "1-2-4-3": ((-4.0, -2.4), "1-2-4", 80),   # complete tour 1-2-4-3-1
}
BEST_COST = 80
OPTIMAL_PATH = ["1", "1-2", "1-2-4", "1-2-4-3"]
PANEL_X = 5.2                              # x of the right-hand panel


class LCBranchAndBound(Scene):
    def construct(self):
        self.nodes, self.bounds, self.edges = {}, {}, {}
        self.live = []          # names of live nodes (the priority queue)
        self.caption = None
        self.queue = None

        self.scene1_title()
        self.scene2_problem()
        self.scene3_root()
        self.scene4_branching()
        self.scene5_queue()
        self.scene6_selection()
        self.scene7_expansion()
        self.scene8_bounding()
        self.scene9_repetition()
        self.scene10_pruning()
        self.scene11_optimal()
        self.scene12_summary()

    # ------------------------------------------------------------------
    # 2. HELPER FUNCTIONS
    # ------------------------------------------------------------------
    def say(self, text):
        """Show / replace the caption at the bottom of the screen."""
        new = Text(text, font_size=24).to_edge(DOWN, buff=0.3)
        if self.caption is None:
            self.play(FadeIn(new))
        else:
            self.play(ReplacementTransform(self.caption, new))
        self.caption = new

    def make_matrix(self, M, title):
        """Build a 4x4 matrix (with row/column numbers) from Text objects."""
        cells = [Text("i/j", font_size=22, color=GREY)]
        cells += [Text(str(j), font_size=30, color=YELLOW) for j in range(1, 5)]
        for i in range(4):
            cells.append(Text(str(i + 1), font_size=30, color=YELLOW))
            cells += [Text(str(v), font_size=34) for v in M[i]]
        grid = VGroup(*cells).arrange_in_grid(rows=5, cols=5, buff=0.6)
        head = Text(title, font_size=30).next_to(grid, UP, buff=0.4)
        return VGroup(head, grid).move_to(ORIGIN + UP * 0.2)

    def make_queue(self, items):
        """Rows of the priority-queue panel. items = [(name, bound), ...]."""
        rows = VGroup()
        for name, b in items:
            box = Rectangle(width=3.0, height=0.45, stroke_width=2)
            txt = Text(f"{name}  :  {b}", font_size=20).move_to(box)
            rows.add(VGroup(box, txt))
        if len(rows) == 0:
            rows.add(Text("(empty)", font_size=20, color=GREY))
        rows.arrange(DOWN, buff=0.08)
        return rows.next_to(self.queue_title, DOWN, buff=0.25)

    def refresh_queue(self):
        """Redraw the queue, least cost first (ties: deeper node first)."""
        order = sorted(self.live, key=lambda n: (TREE[n][2], -n.count("-")))
        new = self.make_queue([(n, TREE[n][2]) for n in order])
        self.play(FadeOut(self.queue), FadeIn(new), run_time=0.6)
        self.queue = new

    def add_node(self, name):
        pos, parent, _ = TREE[name]
        box = RoundedRectangle(corner_radius=0.1, width=1.6, height=0.5)
        label = Text(name, font_size=22)
        node = VGroup(box, label).move_to([pos[0], pos[1], 0])
        self.nodes[name] = node
        if parent is None:
            return node, None
        edge = Line(self.nodes[parent][0].get_bottom(), box.get_top(), color=GREY)
        self.edges[name] = edge
        return node, edge

    def make_bound(self, name):
        b = TREE[name][2]
        word = "cost" if name == "1-2-4-3" else "bound"
        txt = Text(f"{word} = {b}", font_size=18, color=BLUE_B)
        txt.next_to(self.nodes[name][0], DOWN, buff=0.08)
        self.bounds[name] = txt
        return txt

    def branch(self, children):
        """Branching: children appear below their parent."""
        anims = []
        for c in children:
            node, edge = self.add_node(c)
            anims += [Create(edge), FadeIn(node)]
        self.play(*anims)

    def bound(self, children):
        """Bounding: show the bound next to each new node."""
        self.play(*[FadeIn(self.make_bound(c)) for c in children])

    def select(self, name):
        """Highlight the least-cost live node and make it the E-node."""
        if self.live:                                # highlight top queue row
            self.play(self.queue[0][0].animate.set_color(YELLOW), run_time=0.5)
        rect = SurroundingRectangle(self.nodes[name], color=YELLOW, buff=0.1)
        tag = Text("E-node", font_size=18, color=YELLOW).next_to(rect, UP, buff=0.03)
        self.play(Create(rect), FadeIn(tag))
        if name in self.live:
            self.live.remove(name)
            self.refresh_queue()
        return rect, tag

    def done_expanding(self, rect, tag):
        """Node is now dead (fully expanded): grey it out."""
        self.play(FadeOut(tag), rect.animate.set_color(GREY))

    def mark_pruned(self, names):
        marks = []
        for n in names:
            cross = Cross(self.nodes[n], stroke_color=RED, stroke_width=4)
            tag = Text("PRUNED", font_size=18, color=RED)
            tag.next_to(self.bounds[n], DOWN, buff=0.05)
            marks += [Create(cross), FadeIn(tag)]
        self.play(*marks)

    def set_u(self, value):
        new = Text(f"U (best tour so far) = {value}", font_size=24, color=GREEN)
        new.move_to(self.u_label)
        self.play(ReplacementTransform(self.u_label, new))
        self.u_label = new

    def save_frame(self, filename):
        """Save the current rendered Manim frame as a PNG for the report."""
        from pathlib import Path
        out_dir = Path(__file__).resolve().parent / "figures"
        out_dir.mkdir(parents=True, exist_ok=True)
        from PIL import Image
        frame = self.renderer.get_frame()
        Image.fromarray(frame).save(out_dir / filename)

    # ------------------------------------------------------------------
    # 3. SCENES
    # ------------------------------------------------------------------
    def scene1_title(self):
        title = Text("Least Cost (LC) Branch & Bound", font_size=48)
        sub = Text("4-city Travelling Salesman Problem", font_size=28, color=GREY)
        sub.next_to(title, DOWN, buff=0.4)
        self.play(Write(title), FadeIn(sub))
        self.wait(1.5)
        self.play(FadeOut(title), FadeOut(sub))

    def scene2_problem(self):
        original = self.make_matrix(COST, "Cost matrix")
        self.play(FadeIn(original))
        self.say("Find the cheapest tour starting and ending at city 1")
        self.wait(1.5)
        self.say("Row minima: 10+10+15+20 = 55,  column minima: 0+0+5+10 = 15")
        reduced = self.make_matrix(REDUCED, "Reduced matrix")
        self.play(ReplacementTransform(original, reduced))
        self.wait(1)
        self.say(f"Root bound = {ROW_MINIMA} + {COL_MINIMA} = {ROOT_BOUND}")
        self.wait(2)
        self.play(FadeOut(reduced))

    def scene3_root(self):
        self.small_title = Text("LC Branch & Bound: 4-city TSP", font_size=26)
        self.small_title.to_corner(UL)
        self.u_label = Text("U (best tour so far) = ∞", font_size=24, color=GREEN)
        self.u_label.move_to([PANEL_X, 3.5, 0])
        self.queue_title = Text("Priority queue (min first)", font_size=22)
        self.queue_title.move_to([PANEL_X, 2.7, 0])
        self.queue = self.make_queue([])
        self.play(FadeIn(self.small_title), FadeIn(self.u_label),
                  FadeIn(self.queue_title), FadeIn(self.queue))

        node, _ = self.add_node("1")
        self.say("Root of the state-space tree: city 1, no decisions made yet")
        self.play(FadeIn(node))
        self.play(FadeIn(self.make_bound("1")))
        self.live.append("1")
        self.refresh_queue()
        self.wait(1)
        self.save_frame("frame1.png")

    def scene4_branching(self):
        self.say("The root is the only live node, so it is the first E-node")
        rect, tag = self.select("1")
        self.say("Branching: choose the next city 2, 3 or 4")
        children = ["1-2", "1-3", "1-4"]
        self.branch(children)
        self.say("Bounding: each child gets a bound from matrix reduction")
        self.bound(children)
        self.done_expanding(rect, tag)
        self.live += children

    def scene5_queue(self):
        self.say("Live nodes go into a min-priority queue, least cost first")
        self.refresh_queue()
        self.wait(2)
        self.save_frame("frame2.png")

    def scene6_selection(self):
        self.say("Least-cost live node: 1-4 (bound 75) becomes the E-node")
        self.rect, self.tag = self.select("1-4")
        self.wait(1.5)

    def scene7_expansion(self):
        self.say("Expansion: generate the children of 1-4")
        self.children_14 = ["1-4-2", "1-4-3"]
        self.branch(self.children_14)

    def scene8_bounding(self):
        self.say("Bounding: 75 + 0 + 20 = 95 for both children")
        self.bound(self.children_14)
        self.done_expanding(self.rect, self.tag)
        self.live += self.children_14
        self.refresh_queue()
        self.wait(1)

    def scene9_repetition(self):
        # --- E-node 1-2 ---
        self.say("Repeat: least cost is 1-2 (bound 80), so expand it")
        rect, tag = self.select("1-2")
        kids = ["1-2-3", "1-2-4"]
        self.branch(kids)
        self.bound(kids)
        self.done_expanding(rect, tag)
        self.live += kids
        self.refresh_queue()

        # --- E-node 1-2-4 ---
        self.say("Next least cost: 1-2-4 (bound 80), expand it")
        rect, tag = self.select("1-2-4")
        self.branch(["1-2-4-3"])
        self.bound(["1-2-4-3"])
        self.done_expanding(rect, tag)
        self.live.append("1-2-4-3")
        self.refresh_queue()

        # --- complete tour is taken out of the queue ---
        self.say("Complete tour 1-2-4-3-1 has the least cost: U = 80")
        rect, tag = self.select("1-2-4-3")
        self.set_u(BEST_COST)
        self.play(FadeOut(tag), rect.animate.set_color(GREEN))
        self.wait(1)

    def scene10_pruning(self):
        self.say("Next node 1-3 has bound 80, not better than U = 80")
        self.play(self.queue[0][0].animate.set_color(RED), run_time=0.5)
        self.mark_pruned(["1-3"])
        self.live.remove("1-3")
        self.refresh_queue()
        self.say("The remaining live nodes have bound 95 >= 80: all pruned")
        rest = list(self.live)
        self.mark_pruned(rest)
        self.live.clear()
        self.refresh_queue()
        self.wait(2)
        self.save_frame("frame3.png")

    def scene11_optimal(self):
        anims = []
        for n in OPTIMAL_PATH:
            anims.append(self.nodes[n][0].animate.set_color(GREEN))
            if n in self.edges:
                anims.append(self.edges[n].animate.set_color(GREEN).set_stroke(width=6))
        self.play(*anims)
        result = VGroup(
            Text("Optimal tour:", font_size=26),
            Text("1 → 2 → 4 → 3 → 1", font_size=30, color=GREEN),
            Text("10+25+30+15 = 80", font_size=26),
        ).arrange(DOWN, buff=0.25).move_to([PANEL_X, -1.0, 0])
        self.say(f"Optimal solution found: minimum cost = {BEST_COST}")
        self.play(FadeIn(result))
        self.wait(3)
        self.save_frame("frame4.png")

    def scene12_summary(self):
        self.play(*[FadeOut(m) for m in self.mobjects])
        self.caption = None
        line = Text("Branch → Bound → Select Least Cost → Expand → Prune → Repeat",
                    font_size=32)
        if line.width > 13:
            line.scale_to_fit_width(13)
        note = Text(f"Optimal tour cost = {BEST_COST}", font_size=28, color=GREEN)
        note.next_to(line, DOWN, buff=0.6)
        self.play(Write(line))
        self.play(FadeIn(note))
        self.wait(3)
