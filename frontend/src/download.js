const JSON_INDENT = 2;

export function save_json_file(file_name, data) {
  const blob = new Blob([JSON.stringify(data, null, JSON_INDENT)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = file_name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
