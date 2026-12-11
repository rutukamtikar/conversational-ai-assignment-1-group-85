from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

DOCS_DIR = Path(__file__).resolve().parent

def box(ax, x, y, w, h, text, fc="#E8F0FE", ec="#1a4f9c", fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)

def arrow(ax, p, q, label=None, color="#333", style="-|>", rad=0.0, lx=0, ly=0.12, fs=7):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=1.2,
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        ax.text((p[0]+q[0])/2 + lx, (p[1]+q[1])/2 + ly, label, ha="center", fontsize=fs, color=color)

# ---------- Diagram 1: overall architecture
fig, ax = plt.subplots(figsize=(11, 5.6)); ax.set_xlim(0, 11); ax.set_ylim(0, 5.6); ax.axis("off")
ax.text(5.5, 5.35, "Diagram 1 - Overall architecture: Agricultural Knowledge Navigator (P35)", ha="center", fontsize=11, fontweight="bold")
box(ax, 0.2, 2.3, 1.4, 0.9, "User\n(Streamlit chat\nor CLI text)", "#FFF4E0", "#b36b00", bold=True)
box(ax, 2.0, 2.3, 1.9, 0.9, "Input validation\n(empty / length /\ncontrol chars)", "#E8F0FE")
box(ax, 4.3, 2.0, 2.4, 1.5, "ORCHESTRATOR\n(agent.py)\ngoal / action loop:\nclarify | answer | decline", "#D6E4FF", bold=True)
box(ax, 7.2, 3.7, 3.4, 1.0, "L6  Retrieval\nChroma vector store + hybrid\nscore (LSA dense + TF-IDF sparse)", "#E3F6E5", "#1d7a2e")
box(ax, 7.2, 2.35, 3.4, 1.0, "L7-L8  Grounded RAG\nre-rank, LLM (Groq) or extractive\nanswer + [n] cites, retry, routing", "#E3F6E5", "#1d7a2e")
box(ax, 7.2, 0.95, 3.4, 1.0, "Knowledge base (synthetic)\n15 files -> 118 section chunks\n(crop, topic metadata)", "#F3F3F3", "#555")
box(ax, 4.3, 0.3, 2.4, 1.0, "Conversation state (L3)\ncrop, topic, pending\nquestion, history", "#FFE3E3", "#a02020")
box(ax, 2.0, 0.3, 1.9, 1.0, "Policy rules\n(no products/doses)", "#E8F0FE")
box(ax, 2.0, 3.9, 1.9, 0.9, "Output validation\n(every sentence cited)", "#E8F0FE")
box(ax, 4.3, 3.95, 2.4, 0.85, "Logger (JSONL)\nevidence/logs", "#F3F3F3", "#555")
arrow(ax, (1.6, 2.75), (2.0, 2.75)); arrow(ax, (3.9, 2.75), (4.3, 2.75))
arrow(ax, (6.7, 3.1), (7.2, 4.1), "query", lx=-0.1, ly=0.15); arrow(ax, (7.2, 3.9), (6.7, 3.4), rad=-0.2)
arrow(ax, (6.7, 2.75), (7.2, 2.85)); arrow(ax, (8.9, 3.7), (8.9, 3.35), "top-k hits", lx=0.6, ly=0)
arrow(ax, (8.9, 2.35), (8.9, 1.95), "chunks", lx=0.55, ly=0); arrow(ax, (5.5, 2.0), (5.5, 1.3), "read / update", lx=0.6, ly=0, color="#a02020")
arrow(ax, (4.3, 2.3), (3.9, 1.1), "check", lx=-0.1, ly=-0.2)
arrow(ax, (4.9, 3.5), (3.9, 4.2), "answer", lx=-0.1, ly=0.15); arrow(ax, (2.0, 4.35), (0.9, 3.2), "validated reply", lx=-0.5, ly=0.2)
arrow(ax, (5.9, 3.5), (5.9, 3.95), "log", lx=0.25, ly=0, style="->")
plt.tight_layout(); plt.savefig(DOCS_DIR / "diagram1_overall_architecture.png", dpi=170); plt.close()

# ---------- Diagram 2: component / per-turn flow
fig, ax = plt.subplots(figsize=(11, 7.6)); ax.set_xlim(0, 11); ax.set_ylim(0, 7.6); ax.axis("off")
ax.text(5.5, 7.35, "Diagram 2 - Component-level flow of one conversation turn (state read/write marked)", ha="center", fontsize=11, fontweight="bold")
steps = [
 (0.2, 6.2, 3.0, 0.8, "1. validate_input\nguardrails.py", "#E8F0FE"),
 (0.2, 5.0, 3.0, 0.8, "2. commands / greeting\n(/reset clears state)", "#E8F0FE"),
 (0.2, 3.8, 3.0, 0.8, "3. policy: product/dose?\n-> decline + cited safety text", "#E8F0FE"),
 (0.2, 2.6, 3.0, 0.8, "4. NLU: crop + topic\nnlu.py (rules)", "#E8F0FE"),
 (0.2, 1.4, 3.0, 0.8, "5. merge with state:\nremembered crop / topic", "#FFE3E3"),
]
for x, y, w, h, t, c in steps: box(ax, x, y, w, h, t, c, "#a02020" if c == "#FFE3E3" else "#1a4f9c")
for i in range(4): arrow(ax, (1.7, steps[i][1]), (1.7, steps[i+1][1] + 0.8))
box(ax, 4.2, 5.7, 3.0, 1.2, "6. routing probe (user words only)\nretrieve-probe[0] raw, [1] expanded\nout of scope? -> fallback\ngeneral beats crop? -> general", "#E3F6E5", "#1d7a2e", fs=8)
box(ax, 4.2, 4.3, 3.0, 1.0, "7. decide: ambiguous across crops?\n-> CLARIFY (store pending question)", "#FFE3E3", "#a02020", fs=8.5)
box(ax, 4.2, 2.9, 3.0, 1.1, "8. retrieve (Chroma) with crop filter\nretry: expanded query, then\ndrop filter (max 3 attempts)", "#E3F6E5", "#1d7a2e", fs=8.5)
box(ax, 4.2, 1.5, 3.0, 1.0, "9. re-rank + answer: LLM (llm.py)\nor extractive (generator.py);\nsame-crop or general notes only", "#E3F6E5", "#1d7a2e", fs=8.5)
box(ax, 7.9, 3.4, 2.9, 1.1, "10. validate output: citations,\nno invented numbers, overlap;\nelse extractive / fallback", "#E8F0FE")
box(ax, 7.9, 1.9, 2.9, 1.0, "11. update state + history\n+ write JSONL trace", "#FFE3E3", "#a02020")
box(ax, 7.9, 0.4, 2.9, 0.9, "12. reply to user\n(answer / clarify / decline /\nfallback / invalid)", "#FFF4E0", "#b36b00")
arrow(ax, (3.2, 1.8), (4.2, 6.2), rad=-0.25, color="#a02020")
arrow(ax, (5.7, 5.7), (5.7, 5.3)); arrow(ax, (5.7, 4.3), (5.7, 4.0)); arrow(ax, (5.7, 2.9), (5.7, 2.5))
arrow(ax, (7.2, 2.0), (7.9, 3.8), rad=0.2); arrow(ax, (9.35, 3.4), (9.35, 2.9)); arrow(ax, (9.35, 1.9), (9.35, 1.3))
arrow(ax, (7.9, 2.3), (3.2, 1.6), rad=0.35, color="#a02020")
ax.text(0.2, 0.55, "Red = conversation state.  READ in step 5 (remembered crop/topic) and step 7 (pending question);\nWRITE in step 7 (store pending question) and step 11 (crop, topic, history).  Red arrows: state read (5->6) and write (11->5).", fontsize=8, color="#a02020", va="center")
plt.tight_layout(); plt.savefig(DOCS_DIR / "diagram2_component_flow.png", dpi=170); plt.close()
print("ok")
