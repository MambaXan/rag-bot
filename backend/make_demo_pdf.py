from fpdf import FPDF

TEXT = """Bright Smile Dental Clinic - Patient FAQ

Opening hours
We are open Monday to Friday from 9:00 to 18:00 and on Saturday from 9:00 to 13:00. The clinic is closed on Sunday.

Location
Example Street 12, Milan. The clinic is a 5 minute walk from the metro station.

Prices
Check-up: EUR 60. Professional cleaning: EUR 90. Teeth whitening: EUR 250. Fillings start from EUR 120. Crowns start from EUR 450.

Cancellations
Appointments can be cancelled free of charge up to 24 hours before the visit. Later cancellations are charged a fee of EUR 30.

Payment
We accept cards, cash and bank transfer. For treatments above EUR 500 we offer installments up to 12 months with 0% interest.

Emergencies
We keep same-day emergency slots. Call +39 02 0000 0000 before 11:00 to get a place on the same day.

Children
We treat children from the age of 3. The first visit for a child is free.

Insurance
We work with the major dental insurers. Please bring your policy number to the first visit.

X-rays
We use low-radiation digital X-rays. A panoramic X-ray is included in the first visit.

Languages
Our staff speaks Italian, English and Russian.
"""

pdf = FPDF()
pdf.add_page()
pdf.set_font("Helvetica", size=12)
for block in TEXT.split("\n\n"):
    pdf.multi_cell(0, 7, block, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
pdf.output("demo_faq.pdf")