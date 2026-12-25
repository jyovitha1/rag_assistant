"""Generate 3 small synthetic papers (fictional data) with known answers."""
from pathlib import Path
import fitz

OUT = Path(__file__).parent / "papers"


def text_page(doc, title, body):
    p = doc.new_page()
    p.insert_text((50, 60), title, fontsize=15)
    p.insert_textbox(fitz.Rect(50, 90, 545, 400), body, fontsize=11)
    return p


def table(doc, title, rows):
    p = text_page(doc, title, "")
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            box = fitz.Rect(60 + c * 160, 100 + r * 30, 220 + c * 160, 130 + r * 30)
            p.draw_rect(box)
            p.insert_text((box.x0 + 8, box.y0 + 19), cell, fontsize=11)


def chart(doc, title, bars):
    p = text_page(doc, title, "")
    for v in range(0, 101, 20):
        y = 400 - v * 2.5
        p.draw_line((80, y), (500, y), color=(.8, .8, .8))
        p.insert_text((50, y + 4), str(v), fontsize=10)
    for i, (name, v) in enumerate(bars):
        x = 120 + i * 130
        p.draw_rect(fitz.Rect(x, 400 - v * 2.5, x + 70, 400), fill=(.2, .4, .7))
        p.insert_text((x + 10, 420), name, fontsize=11)


def scan_last(doc):
    """Replace the last page with an image of itself, so it has no text layer."""
    png = doc[-1].get_pixmap(dpi=200).tobytes("png")
    doc.delete_page(-1)
    p = doc.new_page()
    p.insert_image(p.rect, stream=png)


def main():
    OUT.mkdir(exist_ok=True)
    d = fitz.open()
    text_page(d, "Solar Forecasting Study", "We compare three forecasting models on rooftop solar data from 12 sites.")
    table(d, "Table 1: Forecast error", [["Model", "MAE (kW)"], ["Linear", "4.8"], ["Forest", "3.1"], ["LSTM", "2.6"]])
    chart(d, "Figure 1: Uptime (%) by site", [("North", 90), ("South", 70), ("East", 50)])
    d.save(OUT / "solar.pdf")
    d = fitz.open()
    text_page(d, "Crop Trial Report", "This trial measured wheat yield under three irrigation schedules.")
    table(d, "Table 1: Wheat yield", [["Schedule", "Yield (t/ha)"], ["Weekly", "3.4"], ["Biweekly", "2.9"], ["Drip", "4.2"]])
    scan_last(d)
    chart(d, "Figure 1: Germination rate (%)", [("Seed A", 80), ("Seed B", 60), ("Seed C", 40)])
    d.save(OUT / "crops.pdf")
    d = fitz.open()
    text_page(d, "Network Latency Analysis", "We study cache placement and its effect on request latency.")
    chart(d, "Figure 1: Cache hit rate (%)", [("LRU", 60), ("LFU", 70), ("Hybrid", 90)])
    scan_last(d)
    table(d, "Table 1: Median latency", [["Placement", "Latency (ms)"], ["Origin", "180"], ["Regional", "95"], ["Edge", "42"]])
    d.save(OUT / "network.pdf")


if __name__ == "__main__":
    main()
