import { useState } from "react";
import { get_my_data } from "../api.js";
import ActionButton from "../components/ActionButton.jsx";
import CardSection from "../components/CardSection.jsx";
import { save_json_file } from "../download.js";
import { format_count, format_date_time } from "../formatting.js";

const FILE_NAME = "chessgraph-my-data.json";

function describe_export(my_data) {
  const notes = format_count(my_data.notes.length, "note", "notes");
  const comments = format_count(my_data.comments.length, "comment", "comments");
  const likes = format_count(my_data.likes.length, "like", "likes");
  return `Downloaded ${notes}, ${comments} and ${likes} (exported ${format_date_time(my_data.exported_at)}).`;
}

export default function MyDataPage() {
  const [summary, set_summary] = useState("");

  function download_my_data() {
    return get_my_data().then((my_data) => {
      save_json_file(FILE_NAME, my_data);
      set_summary(describe_export(my_data));
    });
  }

  return (
    <main className="page">
      <h1>My data</h1>
      <CardSection title="Download my data">
        <p>The download contains every note, comment and like you have made, newest first. It is saved as one JSON file.</p>
        <div className="form_buttons">
          <ActionButton label="Download my data" send_action={download_my_data} on_changed={() => null} />
        </div>
        {summary && <p className="done_text" role="status">{summary}</p>}
      </CardSection>
    </main>
  );
}
