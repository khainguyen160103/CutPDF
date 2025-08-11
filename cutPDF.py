import PyPDF2

def cut_pdf_by_pages(input_path, output_path, start_page, end_page):
    with open(input_path, 'rb') as input_file:
        reader = PyPDF2.PdfReader(input_file)
        writer = PyPDF2.PdfWriter()
        for page_num in range(start_page - 1, end_page):  # 1-indexed
            writer.add_page(reader.pages[page_num])
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)