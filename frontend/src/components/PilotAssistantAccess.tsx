/* global JsonWebKey, CustomEvent */

import { useState, type FormEvent } from "react";
import { requestPilotDriveToken } from "../auth/googleIdentity";
import { chooseDriveFile } from "../auth/googlePicker";
import { createPilotDrive } from "../api/pilotDrive";
import { decryptPilotData, derivePilotKey, type PilotEnvelope } from "../domain/pilotEncryption";
import { VadhiyarDatabase } from "../db/database";
import { bootstrapPilotProjection, type PilotProjection } from "../sync/pilotBootstrap";
import { isProjectionUsable, isPilotAuthorizationFailure, lockPilotCache } from "../sync/pilotProjection";
import { enqueuePilotRequest, flushPilotRequest } from "../sync/pilotRequestOutbox";
import { requestKeyFingerprint, validateRequestChannelMetadata, type PilotMutationRequest } from "../domain/pilotRequests";
import { describePilotError } from "../domain/pilotErrors";

export function PilotAssistantAccess({ onProjectionUnlocked }: { onProjectionUnlocked?: (projection: PilotProjection) => Promise<void> | void }) {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  const [fileId, setFileId] = useState("");
  const [passphrase, setPassphrase] = useState("");
  const [state, setState] = useState<"IDLE" | "CONNECTING" | "UNLOCKED" | "ERROR">("IDLE");
  const [errorMessage, setErrorMessage] = useState<string>();
  const [token, setToken] = useState<string>();
  const [projection, setProjection] = useState<PilotProjection>();
  const [requestFileId, setRequestFileId] = useState<string>();
  const [requestMessage, setRequestMessage] = useState<string>();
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
      const account = await drive.about();
      if (!account.emailAddress) throw new Error("DRIVE_ACCOUNT_MISSING");
      const authorizationVersion = Number(metadata.appProperties?.authorizationVersion ?? "0");
      const expiresAt = metadata.appProperties?.expiresAt ?? "";
      if (!isProjectionUsable({ expiresAt, authorizationVersion, revoked: metadata.appProperties?.revoked === "true" }, new Date(), authorizationVersion)) throw new Error("PROJECTION_EXPIRED_OR_REVOKED");
      const salt = JSON.parse(metadata.appProperties?.salt ?? "null") as number[] | null;
      if (!salt || !Array.isArray(salt)) throw new Error("PROJECTION_METADATA_INVALID");
      const key = await derivePilotKey(passphrase, salt);
      const projection = await decryptPilotData(key, metadata.appProperties?.workspaceId ?? "", "assistant-projection", await drive.read(fileId.trim()) as PilotEnvelope) as PilotProjection;
      if (!projection.recipient) throw new Error("PROJECTION_RECIPIENT_MISSING");
      const database = new VadhiyarDatabase({ environment: import.meta.env.VITE_ENVIRONMENT || "production", googleSubject: account.permissionId ?? account.emailAddress, datasetGeneration: projection.datasetGeneration });
      await bootstrapPilotProjection(database, projection, { environment: import.meta.env.VITE_ENVIRONMENT || "production", googleSubject: account.permissionId ?? account.emailAddress, accountEmail: account.emailAddress });
      globalThis.localStorage?.setItem("vadhiyar-pilot-cache-identity", JSON.stringify({ environment: import.meta.env.VITE_ENVIRONMENT || "production", googleSubject: account.permissionId ?? account.emailAddress, datasetGeneration: projection.datasetGeneration }));
      await onProjectionUnlocked?.(projection);
      globalThis.dispatchEvent?.(new CustomEvent("pilot-projection-unlocked", { detail: projection }));
      setProjection(projection);
      setPassphrase("");
      setState("UNLOCKED");
    } catch (error) {
      if (isPilotAuthorizationFailure(error)) {
        const cachedIdentity = globalThis.localStorage?.getItem("vadhiyar-pilot-cache-identity");
        if (cachedIdentity) {
          try { const database = new VadhiyarDatabase(JSON.parse(cachedIdentity)); await lockPilotCache(database); await database.close(); globalThis.dispatchEvent?.(new CustomEvent("pilot-projection-locked")); } catch { /* denial remains visible even if local cleanup is unavailable */ }
        }
      }
      setErrorMessage(describePilotError(error).message); setState("ERROR");
    }
  };
  const chooseRequestFile = async () => {
    const apiKey = import.meta.env.VITE_GOOGLE_PICKER_API_KEY;
    if (!apiKey) { setErrorMessage("GOOGLE_PICKER_API_KEY_MISSING"); setState("ERROR"); return; }
    try {
      const activeToken = token ?? await requestPilotDriveToken(clientId);
      const picked = await chooseDriveFile(apiKey, "567812680372", activeToken);
      const metadata = await createPilotDrive(() => activeToken).metadata(picked.id);
      if (!projection) throw new Error("PROJECTION_REQUIRED_BEFORE_REQUEST_CHANNEL");
      validateRequestChannelMetadata(metadata.appProperties, { workspaceId: projection.workspaceId, assistantId: projection.recipient, recipient: projection.recipient, requestKeyFingerprint: requestKeyFingerprint(projection.requestPublicKeyJwk as JsonWebKey) });
      setToken(activeToken);
      setRequestFileId(picked.id);
      setRequestMessage("Request channel selected. Confirmations can be queued offline.");
    } catch (error) { setErrorMessage(error instanceof Error ? error.message : "GOOGLE_PICKER_FAILED"); setState("ERROR"); }
  };
  const confirmAssignment = async (assignment: Record<string, unknown>) => {
    if (!projection || !requestFileId || typeof projection.requestPublicKeyJwk !== "object") { setRequestMessage("Choose the assistant request channel before confirming."); return; }
    const assignmentId = typeof assignment.id === "string" ? assignment.id : "";
    const expectedVersion = typeof assignment.version === "number" ? assignment.version : 0;
    if (!assignmentId || !expectedVersion) { setRequestMessage("Assignment version is unavailable."); return; }
    const request: PilotMutationRequest = { requestId: globalThis.crypto.randomUUID(), workspaceId: projection.workspaceId, assistantId: projection.recipient, assignmentId, expectedVersion, type: "CONFIRM_ASSIGNMENT", createdAt: new Date().toISOString() };
    const database = new VadhiyarDatabase({ environment: import.meta.env.VITE_ENVIRONMENT || "production", googleSubject: projection.recipient, datasetGeneration: projection.datasetGeneration });
    await enqueuePilotRequest(database, request);
    if (globalThis.navigator?.onLine === false) { setRequestMessage("Confirmation queued offline."); return; }
    try {
      const result = await flushPilotRequest(createPilotDrive(() => token ?? ""), projection.requestPublicKeyJwk as JsonWebKey, request, requestFileId);
      setRequestMessage(result === "SUBMITTED" ? "Confirmation submitted for admin review." : result === "RETRY" ? "Confirmation queued; request channel will retry." : result === "WRITE_OUTCOME_UNKNOWN" ? "The request write outcome is unknown. Re-select the request channel and reconcile before retrying." : "Confirmation needs review before retry.");
    } catch { setRequestMessage("Confirmation queued; request channel will retry."); }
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

  return <section className="panel"><h2>Assistant projection</h2><p className="muted">Select the read-only encrypted projection shared by the admin.</p><button type="button" onClick={() => void chooseProjection()} disabled={state === "CONNECTING"}>{state === "CONNECTING" ? "Opening Google Drive…" : "Choose projection from Drive"}</button>{fileId && <p className="muted">Selected file: {fileId}</p>}{fileId && <form onSubmit={(event) => void unlock(event)}><label>Assistant projection passphrase<input aria-label="Assistant projection passphrase" type="password" minLength={12} value={passphrase} onChange={(event) => setPassphrase(event.target.value)} autoComplete="current-password" /></label><button type="submit" disabled={state === "CONNECTING"}>{state === "CONNECTING" ? "Unlocking projection…" : "Unlock assistant projection"}</button></form>}{state === "UNLOCKED" && <><p className="muted">Assistant projection unlocked successfully.</p><button type="button" onClick={() => void chooseRequestFile()}>Choose request channel from Drive</button>{requestFileId && <p className="muted">Request channel selected: {requestFileId}</p>}{projection?.assignments?.map((assignment) => <div className="attention" key={String(assignment.id)}><strong>{String(assignment.assignedRole ?? "Assignment")}</strong><span>{String(assignment.assignmentStatus ?? "PENDING")}</span>{assignment.assignmentStatus === "PENDING" && <button type="button" onClick={() => void confirmAssignment(assignment)}>Confirm assignment</button>}</div>)}{requestMessage && <p className="muted">{requestMessage}</p>}</>}{state === "ERROR" && <p className="reason">Projection could not be opened. {errorMessage ?? "Check the selected file, account permission, and passphrase."}</p>}</section>;
}
