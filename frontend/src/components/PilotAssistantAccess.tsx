import { useState, type FormEvent } from "react";
import { requestPilotDriveToken } from "../auth/googleIdentity";
import { chooseDriveFile } from "../auth/googlePicker";
import { createPilotDrive } from "../api/pilotDrive";
import { decryptPilotData, derivePilotKey, type PilotEnvelope } from "../domain/pilotEncryption";

export function PilotAssistantAccess() {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  const [fileId, setFileId] = useState("");
  const [passphrase, setPassphrase] = useState("");
  const [state, setState] = useState<"IDLE" | "CONNECTING" | "UNLOCKED" | "ERROR">("IDLE");
  const [errorMessage, setErrorMessage] = useState<string>();
  const [token, setToken] = useState<string>();
  if (!clientId) return null;

  const unlock = async (event: FormEvent) => {
    event.preventDefault();
    if (!fileId.trim() || passphrase.length < 12) { setState("ERROR"); return; }
    setState("CONNECTING");
    setErrorMessage(undefined);
    try {
      const activeToken = token ?? await requestPilotDriveToken(clientId);
      setToken(activeToken);
      const drive = createPilotDrive(() => activeToken);
      const metadata = await drive.metadata(fileId.trim());
      const salt = JSON.parse(metadata.appProperties?.salt ?? "null") as number[] | null;
      if (!salt || !Array.isArray(salt)) throw new Error("PROJECTION_METADATA_INVALID");
      const key = await derivePilotKey(passphrase, salt);
      const projection = await decryptPilotData(key, metadata.appProperties?.workspaceId ?? "", "assistant-projection", await drive.read(fileId.trim()) as PilotEnvelope) as { recipient?: string };
      if (!projection.recipient) throw new Error("PROJECTION_RECIPIENT_MISSING");
      setPassphrase("");
      setState("UNLOCKED");
    } catch (error) { setErrorMessage(error instanceof Error ? error.message : "UNKNOWN_ERROR"); setState("ERROR"); }
  };
  const chooseProjection = async () => {
    const apiKey = import.meta.env.VITE_GOOGLE_PICKER_API_KEY;
    if (!apiKey) { setErrorMessage("GOOGLE_PICKER_API_KEY_MISSING"); setState("ERROR"); return; }
    setState("CONNECTING");
    try {
      const activeToken = await requestPilotDriveToken(clientId);
      const picked = await chooseDriveFile(apiKey, "567812680372", activeToken);
      setToken(activeToken);
      setFileId(picked.id);
      setState("IDLE");
    } catch (error) { setErrorMessage(error instanceof Error ? error.message : "GOOGLE_PICKER_FAILED"); setState("ERROR"); }
  };

  return <section className="panel"><h2>Assistant projection</h2><p className="muted">Select the read-only encrypted projection shared by the admin.</p><button type="button" onClick={() => void chooseProjection()} disabled={state === "CONNECTING"}>{state === "CONNECTING" ? "Opening Google Drive…" : "Choose projection from Drive"}</button>{fileId && <p className="muted">Selected file: {fileId}</p>}{fileId && <form onSubmit={(event) => void unlock(event)}><label>Assistant projection passphrase<input aria-label="Assistant projection passphrase" type="password" minLength={12} value={passphrase} onChange={(event) => setPassphrase(event.target.value)} autoComplete="current-password" /></label><button type="submit" disabled={state === "CONNECTING"}>{state === "CONNECTING" ? "Unlocking projection…" : "Unlock assistant projection"}</button></form>}{state === "UNLOCKED" && <p className="muted">Assistant projection unlocked successfully.</p>}{state === "ERROR" && <p className="reason">Projection could not be opened. {errorMessage ?? "Check the selected file, account permission, and passphrase."}</p>}</section>;
}
