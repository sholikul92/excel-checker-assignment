import os
import json
from openpyxl import Workbook
from app.core.excel_processor import get_comparison_data
from app.clients.gemini_client import call_gemini_api
from openpyxl.comments import Comment
from app.utils.deleteFile import delete_files

def get_upload_path():
  return 'uploads'

def analyze_and_score_logic(comparison_data: dict):
  prompt_analysis = f"""
  Anda adalah tutor ahli MS. Excel. Tugas Anda adalah menilai pekerjaan. Tentukan Skor (dari 100) dan berikan Umpan Balik yang spesifik dan mendidik.
  Data Perbandingan: {json.dumps(comparison_data)}

  Instruksi Penilaian:
  - Skor 100 hanya jika struktur rumus dan nilai hasil (output) persis benar.
  - Jika input hasil manual maka berikan skor 40
  - Jika hasil nya benar tapi rumusnya berbeda berikan skor 80
  - Keluaran WAJIB dalam format JSON dengan kunci: 'skor' (integer), rumus yang benar (string) dan 'umpan_balik' (string).
  """

  analysis_result_llm = call_gemini_api(prompt_analysis)

  if analysis_result_llm and isinstance(analysis_result_llm.get('skor'), int):
    return analysis_result_llm
  
  return {
    "skor": 0,
    "umpan_balik": "Sistem gagal menganalisis jawaban secara kognitif. Silakan periksa rumus dan kunci Anda."
  }

def generate_assignment_logic(topic:str, level:str):
  prompt = f"""
    Hasilkan 1 soal praktik Excel unik dengan dataset kecil (8-10 baris) tentang topik {topic} tingkat {level}. 
    
    Semua keluaran (deskripsi, instruksi, dan isi dataset) WAJIB menggunakan Bahasa Indonesia yang formal.
    
    Keluaran WAJIB dalam format JSON dengan dua bagian utama: "problem" dan "correct_answer_key".
    
    Bagian 'problem' WAJIB mengandung empat kunci berikut persis: 
    1. "description" (string, deskripsi soal)
    2. "table_data" (array of arrays, berisi data set dalam Bahasa Indonesia)
    3. "lookup_instruction" (string: instruksi spesifik perhitungan yang dibutuhkan)
    4. "target_cell" (string: alamat sel spesifik, misalnya 'E10', tempat siswa HARUS memasukkan rumusnya).
    
    Bagian 'correct_answer_key' harus mengandung: "required_formula" (string, rumus yang benar), dan "required_output_value" (nilai hasil yang benar).
    """

  assignment_json = call_gemini_api(prompt)

  if assignment_json is None:
    return None, "Gagal menghasilkan soal dari AI"
  
  upload_path = get_upload_path()
  assignment_id = str(os.urandom(8).hex())
  key_path = os.path.join(upload_path, f"{assignment_id}_key.json")

  correct_answer_key = assignment_json.get('correct_answer_key', {})
  problem_data = assignment_json.get('problem', {})

  target_cell = problem_data.get('target_cell')
  if target_cell and 'target_cell' not in correct_answer_key:
    correct_answer_key['target_cell'] = target_cell

  if not correct_answer_key.get('target_cell') or not correct_answer_key.get('required_formula'):
    return None, "AI key is critically incomplete (target cell or required formula missing) after system correction."

  try:
    with open(key_path, 'w') as f:
      json.dump(assignment_json.get('correct_answer_key', {}), f)
  except Exception as e:
    return None, f"Failed to save key: {e}"

  workbook = Workbook()
  sheet = workbook.active

  problem_data = assignment_json.get('problem', {})
  target_cell = problem_data.get('target_cell')

  if 'table_data' in problem_data:
    for row in problem_data['table_data']:
      sheet.append(row)
  
  if target_cell:
    comment_text = f"Intruksi: Masukkan rumus jawaban anda di sel ini untuk menyelesaikan tugas: '{problem_data.get('lookup_instruction', 'Intruksi tidak tersedia')}'."
    comment = Comment(comment_text, author='Sistem Penilaian AI')
    comment.width = 300
    comment.height = 100
    sheet[target_cell].comment = comment

  template_path = os.path.join(upload_path, f"{assignment_id}_template.xlsx")
  workbook.save(template_path)

  return {
    "assignment_id": assignment_id,
    "problem_description": assignment_json['problem']['description'],
    "lookup_instruction": assignment_json['problem']['lookup_instruction'],
    "target_cell": target_cell,
    "template_path": template_path
  }, None

def handle_assessment_submission(assignment_id: str, file_path_student: str):
    upload_path = get_upload_path()
    key_path = os.path.join(upload_path, f"{assignment_id}_key.json")
    template_path = os.path.join(upload_path, f"{assignment_id}_template.xlsx")

    try:
        with open(key_path, 'r') as f:
          correct_answer_key = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        delete_files([file_path_student])
        return None, "Answer key not found. Assignment might be expired."

    comparison_data = get_comparison_data(file_path_student, correct_answer_key)
    
    if comparison_data.get('status') == 'error':
        delete_files([file_path_student, key_path])
        return None, f"Error processing file: {comparison_data.get('message')}"

    analysis_result = analyze_and_score_logic(comparison_data)
    
    delete_files([file_path_student, key_path])
    delete_files([file_path_student, template_path])

    return analysis_result, None