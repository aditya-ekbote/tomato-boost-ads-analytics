"""Build the two-page brief from the validated analytical exports."""
import csv
import os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader

reports=Path(__file__).resolve().parents[1]
results=reports.parent/"analysis/results"
def rows(name):
    with (results/(name+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

stats={r["measure"]:r for r in rows("incrementality_results")}
def number(key,col="estimate"):
    return float(stats[key][col])

k,india=[next(r for r in rows("week21_results") if r["city"]==city) for city in ("Kolkata","India")]
cohort={r["cohort"]:r for r in rows("payment_comparisons")}
recovery=next(r for r in rows("weekly_performance") if r["city"]=="Kolkata" and r["w"]=="22")
assert round(number("matched_attributed_gmv")/number("spend_inr"),5)==round(number("matched_attributed_roas"),5)
assert abs(sum(float(k[f+"_effect_inr"]) for f in ("conversion","sessions","aov"))-float(k["change_inr"]))<.01
fonts=Path(os.environ.get("WINDIR","."))/"Fonts"
for key,filename in [("R","segoeui.ttf"),("B","segoeuib.ttf")]:
    path=os.getenv("READOUT_FONT_"+key) or fonts/filename
    font=TTFont(key,str(path))
    assert 8377 in font.face.charWidths,"Use a font with an INR symbol"
    pdfmetrics.registerFont(font)
path=reports/"executive_readout.pdf"
c=Canvas(str(path),pagesize=A4,invariant=1)
c.setTitle("Tomato Boost Ads Analytics | Executive readout")
c.setAuthor("Tomato Boost Analytics")
W,H=A4
ink="#202731"
gray="#495565"
muted="#566170"
red="#bc292e"
light="#f4f5f6"
rule="#d7dce0"

def box(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)

def text(x,y,s,size=11,font="R",color=ink,align="left"):
    width=pdfmetrics.stringWidth(s,font,size)
    start=x if align=="left" else x-width if align=="right" else x-width/2
    assert start>20 and start+width<W-20,(s,width)
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    c.drawString(start,H-y,s)

def para(y,s,width=511,x=42,size=11,leading=15,color=gray,limit=3):
    lines=simpleSplit(s,"R",size,width)
    assert len(lines)<=limit,lines
    for j,line in enumerate(lines):
        text(x,y+j*leading,line,size,"R",color)

def header(i,title):
    box(42,28,23,4,red)
    text(42,54,"tomato",21,"B",red)
    text(121,54,"Boost Ads Analytics",13,"B")
    text(553,53,"EXECUTIVE READOUT     /     0"+str(i),9,"B",muted,"right")
    box(42,68,511,1,rule)
    text(42,95,title,10,"B",red)

def footer(s):
    box(42,776,511,1,rule)
    para(794,s,size=9,leading=12,limit=2,color=muted)
    c.showPage()

def bars(top,items,scale,unit):
    for i,(label,value,clr) in enumerate(items):
        y=top+i*32
        text(56,y,label,10.5,"B",ink)
        box(221,y-10,242,12,"#e1e5e9")
        box(221,y-10,242*value/scale,12,clr)
        text(538,y+1,f"{value:.3f}×" if unit=="×" else f"{value:.2%}",12,"B",clr,"right")

header(1,"CFO MEMO    /    BOOST PRICING AND INVESTMENT")
text(42,130,"Hold click prices steady.",27,"B")
text(42,162,"Test new demand before scaling.",27,"B")
para(190,"The rollout suggests ₹0.53 in additional sales per ₹1 spent, with no clear evidence of a gain. Test capped bids for new and lapsed customers before increasing budgets.",size=11.3,leading=16,limit=2)
box(42,231,511,167,light)
text(56,255,"Delivered item value per ₹1 of ad spend",13,"B")
bars(285,[("Sales team claim",number("sales_claim"),gray),("Matched attribution",number("matched_attributed_roas"),ink),("Estimated additional sales",number("incremental_roas"),red)],3,"×")
para(376,"Both estimates use the same ₹1,632,699 of spend in four cities. The sales team’s exact rules remain unverified.",x=56,width=482,size=9.6,leading=12,limit=2)
text(42,427,"What changed after launch?",16,"B")
for x,label in [(42,"Estimated market effect"),(328,"Estimate"),(553,"95% confidence interval")]:
    text(x,452,label,10,"B",muted,"left" if x==42 else "right")
for j,(key,label) in enumerate([("additional_orders","Additional delivered orders"),("additional_gmv_inr","Additional GMV"),("incremental_roas","Incremental ROAS")]):
    def fmt(v):
        if j==2:
            return f"{v:.3f}×"
        return ("-" if v<0 else "")+("₹" if j==1 else "")+f"{abs(v):,.0f}"
    y=479+28*j
    box(42,y-18,511,.7,rule)
    text(42,y,label,11)
    text(328,y,fmt(number(key)),11,"B",ink,"right")
    text(553,y,fmt(number(key,"low95"))+" to "+fmt(number(key,"high95")),11,"R",gray,"right")
text(42,573,"Why the difference matters",15,"B")
para(595,"We credited a delivery to the customer’s latest click at that restaurant within 24 hours. That includes people who might have ordered anyway. Across all six months, this rule credits ₹24,289,200 of GMV to Boost, or 3.124× spend.",leading=15)
para(654,"To estimate new demand, we compared the change in all restaurants’ sales in four early cities with the change in five cities still waiting for Boost. We compared April 6 to May 24 with June 1 to July 19, excluding weeks with early ad activity.",leading=15)
box(42,703,511,59,"#fff0ee")
box(42,703,3,59,red)
para(721,"All three intervals include zero. The cities already had different trends before launch. A comparison using only earlier weeks produced a similar sales gap, so the point estimate could reflect changes unrelated to Boost.",x=55,width=485,size=10.4,leading=14,color=ink)
footer("Source  |  Tomato’s nine-city export, April 6 to October 4, 2026. GMV counts delivered items before discounts and excludes fees. The rollout uses city-level changes and approximate Welch intervals. GMV is not profit.")

header(2,"02    /    CHECKOUT INCIDENT AND DECISIONS")
text(42,130,"Kolkata lost 20.9% of weekly GMV",25,"B")
text(42,161,"as payment failures surged.",25,"B")
para(187,f"From August 17-23 to August 24-30, Kolkata GMV fell from ₹{float(k['gmv_20']):,.0f} to ₹{float(k['gmv_21']):,.0f}. Across India, GMV rose ₹{float(india['change_inr']):,.0f}. The national total hid a local checkout problem.",size=11.4,leading=16)
box(42,222,511,164,light)
text(56,246,"Kolkata Android UPI failure rate",13,"B")
bars(275,[(label,float(cohort[key]["failure_rate"]),color) for label,key,color in [
    ("Aug 17-22  /  All versions","previous weekdays",gray),
    ("Aug 24-29  /  v7.4.0","incident",red),
    ("Aug 31-Sep 5  /  All versions","following weekdays",gray)]],.7,"%")
para(365,"On August 24-29, 606 of 940 attempts failed on version 7.4.0. On version 7.3.5, only 4 of 323 failed in the same city, on the same payment method and dates.",x=56,width=482,size=9.5,leading=12,limit=2)
text(42,415,"Lower conversion explains 84% of the ₹396,176 decline",14,"B")
para(437,"Deliveries per session fell from 17.01% to 13.95%. That accounts for ₹334,263 of lost GMV. Smaller baskets account for ₹37,439 and lower traffic for ₹24,474. Citywide payment failures rose from 53 to 648.",leading=15)
para(493,f"By the following week, failures fell to {int(float(recovery['payment_failed']))} and GMV recovered to ₹{float(recovery['gmv']):,.0f}. The pattern points to checkout. Release and gateway logs are needed to establish the cause.",leading=15)
text(42,546,"What leadership should do next",16,"B")
for i,(who,action) in enumerate([
    ("Product  /  Now","Investigate Android UPI logs and alert by city, version and method. The national total missed the local spike. Pause releases when failure rates diverge from peers."),
    ("Sales  /  Now","Label the 24-hour figure as attributed sales. Show the rollout interval separately. Customers who would buy anyway can inflate credited returns."),
    ("Ads  /  Next test","Randomly withhold Boost from a customer group. Compare total deliveries and GMV across all restaurants. Test new or lapsed customers separately to measure substitution."),
    ("Finance  /  Before scaling","Keep current click prices while testing capped bids and small budget shifts against controls. Expand only where extra contribution after costs covers the ad charge.")]):
    y=572+i*51
    box(42,y-12,511,.6,rule)
    text(42,y+4,"0"+str(i+1),10,"B",red)
    para(y+4,who,x=66,width=104,size=10.1,leading=12,color=ink,limit=2)
    para(y+4,action,x=177,width=374,size=10.1,leading=13,color=gray,limit=3)
footer("Source  |  Kolkata orders and sessions, study weeks 20-22. The breakdown averages all six orders of changes in traffic, conversion and basket value. Payment failures overlap with the conversion effect.")
c.save()
pdf=PdfReader(path)
assert len(pdf.pages)==2
for page in pdf.pages:
    assert abs(float(page.mediabox.width)-W)<.01 and abs(float(page.mediabox.height)-H)<.01
    assert "₹" in page.extract_text()
from io import BytesIO
from pypdf import PdfWriter

with (results.parent/"business_questions_results.csv").open(encoding="utf-8-sig") as f:
    answers=list(csv.DictReader(f))
questions=(reports.parent/"datasets/questions.md").read_text(encoding="utf-8-sig").splitlines()[2:]
assert len(answers)==len(questions)==15
buffer=BytesIO()
c=Canvas(buffer,pagesize=A4,invariant=1)
for page,heading in enumerate(["Sales and advertising activity","Returns and performance","Order outcomes and spend"]):
    start=5*page
    header(page+3,f"BUSINESS QUESTIONS    /    {start+1:02} – {start+5:02}")
    text(42,132,heading,23,"B")
    for j,item in enumerate(answers[start:start+5]):
        n=start+j+1
        question=questions[n-1].split(". ",1)[1]
        sql=Path(item["SQL file"])
        assert sql.name.startswith(f"q{n:02}_") and (reports.parent/sql).is_file()
        assert item["Question"].startswith(f"Q{n}.")
        y=174+121*j
        box(42,y-21,511,.7,rule)
        text(42,y,f"{n:02}",11,"B",red)
        text(71,y,question,10.7,"B")
        text(71,y+24,item["Answer"],13,"B",red)
        para(y+44,item["Explanation"],x=71,width=480,size=10.2,leading=13,limit=3)
        text(71,y+88,sql.as_posix(),9,"R",muted)
    footer("Tomato Boost   /   6 April – 4 October 2026   •   Nine cities   •   All amounts in Indian rupees.\nEach entry identifies its SQL file in the project repository.")
c.save()
writer=PdfWriter()
writer.append(pdf)
writer.append(PdfReader(buffer))
writer.add_metadata({"/Title":"Tomato Boost | CFO memo and business questions"})
for i,title in enumerate(["CFO memo","Kolkata checkout incident","Q1–5   Sales and ads","Q6–10   Performance","Q11–15   Outcomes"]):
    writer.add_outline_item(title=title,page_number=i)
submission=reports/"submission_report.pdf"
writer.write(str(submission))
pages=PdfReader(submission).pages
assert len(pages)==5 and "CFO MEMO" in pages[0].extract_text()
for i,item in enumerate(answers):
    body=pages[2+i//5].extract_text()
    assert item["SQL file"] in body and item["Answer"] in body
print("Verified the two-page readout and all 15 answers in the five-page report.")

