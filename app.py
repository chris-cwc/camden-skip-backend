
from flask import Flask, request, jsonify
import pandas as pd
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.text import MIMEText
import smtplib
import tempfile
import os

app = Flask(__name__)

@app.route('/upload', methods=['POST'])
def upload_file():
    file = request.files.get('file')
    rate = float(request.form.get('rate', 0.32))
    name = request.form.get('clientName')
    email = request.form.get('clientEmail')
    phone = request.form.get('clientPhone')
    purpose = request.form.get('purpose')
    paypal = request.form.get('paypalAccount')

    if file.filename.endswith('.csv'):
        df = pd.read_csv(file)
    else:
        return jsonify({"error": "Only .csv files are supported"}), 400

    row_count = len(df)
    total_price = round(row_count * rate, 2)

    # Create PDF invoice
    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = temp_pdf.name
    c = canvas.Canvas(pdf_path, pagesize=LETTER)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(200, 750, "Skip Trace Invoice")
    c.setFont("Helvetica", 12)
    c.drawString(50, 700, f"Name: {name}")
    c.drawString(50, 680, f"Email: {email}")
    c.drawString(50, 660, f"Phone: {phone}")
    c.drawString(50, 640, f"Purpose: {purpose}")
    c.drawString(50, 620, f"Record Count: {row_count}")
    c.drawString(50, 600, f"Rate: ${rate}")
    c.drawString(50, 580, f"Total Due: ${total_price}")
    c.save()

    # Email invoice to client and cc admin
    try:
        smtp_host = 'smtp-relay.brevo.com'
        smtp_port = 587
        smtp_user = '967e72001@smtp-brevo.com'
        smtp_pass = 'Ak1nYc5D9jN7xUpO'

        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = email
        msg['Cc'] = 'camdenwayconsultingllc@gmail.com'
        msg['Subject'] = '🧾 Your Skip Trace Invoice'

        body = f'''
Thank you for your skip trace request.

Here are your invoice details:

Name: {name}
Email: {email}
Phone: {phone}
Purpose: {purpose}
Record Count: {row_count}
Rate: ${rate}
Total Due: ${total_price}

Your invoice is attached to this email.
        '''
        msg.attach(MIMEText(body, 'plain'))

        with open(pdf_path, "rb") as f:
            part = MIMEApplication(f.read(), Name="invoice.pdf")
            part['Content-Disposition'] = 'attachment; filename="invoice.pdf"'
            msg.attach(part)

        server = smtplib.SMTP(smtp_host, smtp_port)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(msg['From'], [email, 'camdenwayconsultingllc@gmail.com'], msg.as_string())
        server.quit()
    except Exception as e:
        print("Email failed:", e)

    os.remove(pdf_path)
    return jsonify({
        "rows": row_count,
        "rate": rate,
        "total_price": total_price
    })

if __name__ == '__main__':
    app.run(debug=True)
