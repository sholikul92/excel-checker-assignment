from openpyxl import load_workbook

def get_comparison_data(student_file_path: str, correct_answer_key: dict) -> dict:
  target_cell = correct_answer_key.get('target_cell')
  required_formula = correct_answer_key.get('required_formula')
  required_output_value = correct_answer_key.get('required_output_value')

  if not target_cell:
    return {
      "status": "error",
      "message": "AI key is incomplete (target_cell missing)."
    }
  if not required_formula or not required_output_value:
        return {"status": "error", "message": "AI key is incomplete (required_formula or output_value missing)."}
  
  try:
    workbook = load_workbook(student_file_path, data_only=False)
    sheet = workbook.active

    student_cell = sheet[target_cell]
    student_formula_str = ""
    student_output_value = None

    if student_cell.value is not None:
      if isinstance(student_cell.value, str) and student_cell.value.startswith('='):
        student_formula_str = student_cell.value
        workbook_data_only = load_workbook(student_file_path, data_only=True)
        sheet_data_only = workbook_data_only.active
        student_output_value = sheet_data_only[target_cell].value
      else:
        student_output_value = student_cell.value
        student_formula_str = str(student_cell.value)

    return {
      "status": "success",
      "target_cell": target_cell,
      "required_formula": required_formula,
      "required_output_value": required_output_value,
      "student_formula": student_formula_str,
      "student_output_value": student_output_value,
    }
  
  except KeyError:
    return {"status": "error", "message": f"Target cell {target_cell} is not found in the sheet."}
  
  except Exception as e:
    return {"status": "error", "message": f"Failed to process Excel file: {e}"}