export default interface ConfigData {
  maxFileSize: number;
  maxDocumentTypes: number;
  maxNumberFiles: number;
}

export const defaultConfig: ConfigData = {
  maxFileSize: 10,
  maxDocumentTypes: 5,
  maxNumberFiles: 50,
};
