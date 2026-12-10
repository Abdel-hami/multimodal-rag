import io


def ocr_image():
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new("RGB", (1100, 180), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 56)
    draw.text((35, 50), "ORCHID reference number 42", font=font, fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def multimodal_pdf():
    import fitz
    pdf = fitz.open()
    page = pdf.new_page(width=600, height=650)
    page.insert_text((50, 45), "ORCHID contract number 42. Delivery is on Monday.", fontsize=14)
    for x in (50, 250, 500):
        page.draw_line((x, 90), (x, 210), color=(0, 0, 0))
    for y in (90, 130, 170, 210):
        page.draw_line((50, y), (500, y), color=(0, 0, 0))
    for x, y, text in [(60, 115, "Item"), (260, 115, "Quantity"), (60, 155, "Orchid"), (260, 155, "42"), (60, 195, "Rose"), (260, 195, "7")]:
        page.insert_text((x, y), text, fontsize=12)
    page.insert_image(fitz.Rect(30, 260, 580, 350), stream=ocr_image())
    result = pdf.tobytes()
    pdf.close()
    return result


def spreadsheet():
    from openpyxl import Workbook
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Orders"
    sheet.append(["Item", "Quantity"])
    sheet.append(["ORCHID", 42])
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
