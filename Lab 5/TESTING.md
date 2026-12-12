# Testing and Validation

Use the supplied sample files in `documents/` for the initial demonstration. Record the actual answer returned by your own run in the **Observed result** column before submission. Do not present expected results as if they were observed.

| # | Test input / action | Expected behavior | Observed result |
|---|---|---|---|
| 1 | Upload `company_handbook.md` | File is accepted, split into chunks, embedded, and listed in the library. | To be completed after running |
| 2 | Upload `product_faq.txt` | File is accepted and indexed. | To be completed after running |
| 3 | Upload a `.docx` file containing paragraphs and a table | Word text and table cells are extracted, chunked, embedded, and listed. | To be completed after running |
| 4 | Ask: `What is the company's remote work policy?` in Document mode | Relevant handbook passage is retrieved; answer cites the handbook source. | To be completed after running |
| 5 | Ask: `What is the return period for a product?` in Document mode | Relevant FAQ passage is retrieved; answer cites the FAQ source. | To be completed after running |
| 6 | Ask a question whose answer is not in the uploaded files | Assistant should state that the documents do not contain enough information instead of inventing an answer. | To be completed after running |
| 7 | Turn Document mode off and ask a general question | The app uses Chat Completion without document retrieval. | To be completed after running |
| 8 | Upload an unsupported file such as `.exe` | File is rejected/skipped and is not indexed. | To be completed after running |
| 9 | Remove an indexed document | The file disappears from the list and its chunks are removed from the current index. | To be completed after running |
| 10 | Ask a question before uploading any documents in Document mode | The app displays a clear message asking the user to upload documents first. | To be completed after running |
| 11 | Upload an image-only/scanned PDF | The app reports that no readable text was extracted; OCR is needed. | To be completed after running |

## Validation observations to discuss

- Does the retrieved source match the topic of the question?
- Does the answer correctly reflect the retrieved text?
- Does the answer include the source filename and PDF page when available?
- What happens when the knowledge base does not contain the answer?
- Does general Chat mode work independently of the document library?
- Are the displayed token and cost estimates consistent with API usage and configured prices?
yes

## Evidence to capture

1. Screenshot of the dashboard before upload.
2. Screenshot showing successfully indexed documents and chunk counts.
3. Screenshot of a question and the generated answer.
4. Screenshot showing expanded retrieved sources and similarity scores.
5. Screenshot showing token usage and estimated cost.
6. Screenshot of an out-of-scope question or unsupported upload showing graceful handling.
