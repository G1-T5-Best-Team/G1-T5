/**
 * UploadDropzone.tsx — drag/drop + file picker; accepts .txt .md .xml .json; POSTs to /api/meetings.
 *
 * Purpose: upload/meeting-selection UI (plan.md §2.5 meetings contract).
 *
 * Exports: 1. UploadDropzone — the component.
 * Consumes: src/api/client.ts + types.ts.
 * Owner: OMARSALMAN1510
 */

import { useRef, useState } from "react";
import { uploadMeeting } from "../../api/client";

const allowedExtensions = [".txt", ".md", ".xml", ".json"];

export function UploadDropzone() {
  const inputRef = useRef<HTMLInputElement>(null);

  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");

  function validateFile(file: File) {
    return allowedExtensions.some((extension) =>
      file.name.toLowerCase().endsWith(extension)
    );
  }

  async function handleFile(file: File) {
    if (!validateFile(file)) {
      setMessage("Only .txt .md .xml .json files are supported.");
      return;
    }

    try {
      setUploading(true);
      setMessage("Uploading...");

      const response = await uploadMeeting(file);

      setMessage(
        `Meeting "${response.title}" uploaded successfully (${response.status})`
      );
    } catch (error) {
      console.error(error);
      setMessage("Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  function handleDrop(event: React.DragEvent<HTMLDivElement>) {
    event.preventDefault();

    const file = event.dataTransfer.files[0];

    if (file) {
      handleFile(file);
    }
  }

  function handleBrowse(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (file) {
      handleFile(file);
    }
  }

  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDrop}
      style={{
        border: "2px dashed #2563eb",
        borderRadius: 12,
        padding: 40,
        textAlign: "center",
        background: "#f8fafc",
      }}
    >
      <h3>Upload Meeting</h3>

      <p>Drag & Drop your meeting file here</p>

      <p>or</p>

      <button
        onClick={() => inputRef.current?.click()}
        disabled={uploading}
      >
        Choose File
      </button>

      <input
        ref={inputRef}
        hidden
        type="file"
        accept=".txt,.md,.xml,.json"
        onChange={handleBrowse}
      />

      {uploading && (
        <p
          style={{
            marginTop: 20,
          }}
        >
          Uploading...
        </p>
      )}

      {message && (
        <p
          style={{
            marginTop: 20,
            fontWeight: 600,
          }}
        >
          {message}
        </p>
      )}
    </div>
  );
}

export default UploadDropzone;