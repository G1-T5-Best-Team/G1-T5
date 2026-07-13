/**
 * UploadDropzone.tsx — drag & drop + file picker for meeting uploads.
 *
 * Purpose:
 * Accepts .txt, .md, .xml, .json files via drag-and-drop or a file picker,
 * uploads them to POST /api/meetings with live upload progress. Uses
 * XMLHttpRequest directly (not client.ts's fetch wrapper) because fetch
 * cannot report upload progress events.
 *
 * Exports: 1. UploadDropzone — the component.
 * Owner: OMARSALMAN1510
 */

import { useCallback, useRef, useState } from "react";
import type { UploadResponse } from "../../api/types";

const ACCEPTED_EXTENSIONS = [".txt", ".md", ".xml", ".json"];
const BASE_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

interface UploadDropzoneProps {
  onUploadSuccess?: (response: UploadResponse) => void;
}

type UploadState =
  | { status: "idle" }
  | { status: "uploading"; progress: number; fileName: string }
  | { status: "success"; fileName: string }
  | { status: "error"; message: string };

function isAcceptedFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => name.endsWith(ext));
}

export function UploadDropzone({ onUploadSuccess }: UploadDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [state, setState] = useState<UploadState>({ status: "idle" });
  const inputRef = useRef<HTMLInputElement>(null);

  const uploadFile = useCallback(
    (file: File) => {
      if (!isAcceptedFile(file)) {
        setState({
          status: "error",
          message: `Unsupported file type. Allowed: ${ACCEPTED_EXTENSIONS.join(", ")}`,
        });
        return;
      }

      const formData = new FormData();
      formData.append("file", file);

      const xhr = new XMLHttpRequest();

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          const progress = Math.round((event.loaded / event.total) * 100);
          setState({ status: "uploading", progress, fileName: file.name });
        }
      };

      xhr.onload = () => {
        // Backend returns 201 on successful upload.
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const response = JSON.parse(xhr.responseText) as UploadResponse;
            setState({ status: "success", fileName: file.name });
            onUploadSuccess?.(response);
          } catch {
            setState({ status: "error", message: "Invalid server response." });
          }
        } else {
          let message = `Upload failed (${xhr.status}).`;
          try {
            const body = JSON.parse(xhr.responseText);
            if (body.detail) message = body.detail;
          } catch {
            // keep default message
          }
          setState({ status: "error", message });
        }
      };

      xhr.onerror = () => {
        setState({ status: "error", message: "Network error during upload." });
      };

      xhr.open("POST", `${BASE_URL}/api/meetings`);
      xhr.send(formData);

      setState({ status: "uploading", progress: 0, fileName: file.name });
    },
    [onUploadSuccess]
  );

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return;
      uploadFile(files[0]);
    },
    [uploadFile]
  );

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    handleFiles(event.dataTransfer.files);
  };

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        style={{
          border: `2px dashed ${isDragging ? "#2563eb" : "#d1d5db"}`,
          borderRadius: 14,
          padding: "40px 20px",
          textAlign: "center",
          background: isDragging ? "#eff6ff" : "#fafafa",
          cursor: "pointer",
          transition: "0.2s",
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_EXTENSIONS.join(",")}
          style={{ display: "none" }}
          onChange={(e) => handleFiles(e.target.files)}
        />

        <p style={{ fontWeight: 600, marginBottom: 6 }}>
          📄 Drag & drop a meeting file here, or click to browse
        </p>

        <p style={{ color: "#6b7280", fontSize: 13 }}>
          Accepted: {ACCEPTED_EXTENSIONS.join(", ")}
        </p>
      </div>

      {state.status === "uploading" && (
        <div style={{ marginTop: 16 }}>
          <p style={{ fontSize: 13, marginBottom: 6 }}>
            Uploading {state.fileName}… {state.progress}%
          </p>

          <div
            style={{
              width: "100%",
              height: 8,
              background: "#e5e7eb",
              borderRadius: 999,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${state.progress}%`,
                height: "100%",
                background: "#2563eb",
                transition: "width 0.2s",
              }}
            />
          </div>
        </div>
      )}

      {state.status === "success" && (
        <p style={{ color: "#16a34a", marginTop: 12 }}>
          ✅ {state.fileName} uploaded successfully.
        </p>
      )}

      {state.status === "error" && (
        <p style={{ color: "#dc2626", marginTop: 12 }}>⚠️ {state.message}</p>
      )}
    </div>
  );
}

export default UploadDropzone;