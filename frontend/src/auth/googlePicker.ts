export interface PickedDriveFile {
  id: string
  name?: string
}

interface PickerApi {
  Action: { PICKED: string; CANCEL: string }
  ViewId: { DOCS: string }
  DocsView: new (viewId?: string) => { setIncludeFolders(value: boolean): unknown; setSelectFolderEnabled(value: boolean): unknown }
  PickerBuilder: new () => PickerBuilderApi
}

interface PickerBuilderApi {
    setDeveloperKey(key: string): PickerBuilderApi
    setAppId(appId: string): PickerBuilderApi
    setOAuthToken(token: string): PickerBuilderApi
    addView(view: unknown): PickerBuilderApi
    setCallback(callback: (data: { action: string; docs?: PickedDriveFile[] }) => void): PickerBuilderApi
    build(): { setVisible(value: boolean): void }
}

interface PickerWindow { google?: { picker?: PickerApi }; gapi?: { load(name: string, callback: () => void): void } }

let pickerPromise: Promise<PickerApi> | undefined

function loadPicker(): Promise<PickerApi> {
  const pickerWindow = window as unknown as PickerWindow
  if (pickerWindow.google?.picker && pickerWindow.gapi) return Promise.resolve(pickerWindow.google.picker)
  if (pickerPromise) return pickerPromise
  pickerPromise = new Promise<PickerApi>((resolve, reject) => {
    const script = document.createElement("script")
    script.src = "https://apis.google.com/js/api.js"
    script.onload = () => pickerWindow.gapi?.load("picker", () => pickerWindow.google?.picker ? resolve(pickerWindow.google.picker) : reject(new Error("GOOGLE_PICKER_UNAVAILABLE")))
    script.onerror = () => reject(new Error("GOOGLE_PICKER_SCRIPT_FAILED"))
    document.head.appendChild(script)
  }).catch((error) => { pickerPromise = undefined; throw error })
  return pickerPromise
}

export async function chooseDriveFile(apiKey: string, appId: string, accessToken: string): Promise<PickedDriveFile> {
  const picker = await loadPicker()
  return new Promise((resolve, reject) => {
    const view = new picker.DocsView(picker.ViewId.DOCS)
    view.setIncludeFolders(false)
    view.setSelectFolderEnabled(false)
    const builder = new picker.PickerBuilder()
    const configured = builder.setDeveloperKey(apiKey)
    const withApp = configured.setAppId(appId)
    const withToken = withApp.setOAuthToken(accessToken)
    const withView = withToken.addView(view)
    const pickerInstance = withView.setCallback((data) => {
      if (data.action === picker.Action.CANCEL) reject(new Error("GOOGLE_PICKER_CANCELLED"))
      else if (data.action === picker.Action.PICKED && data.docs?.[0]?.id) resolve(data.docs[0])
    }).build()
    pickerInstance.setVisible(true)
  })
}
