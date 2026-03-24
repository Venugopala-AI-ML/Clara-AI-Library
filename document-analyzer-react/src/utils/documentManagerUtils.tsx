export const toTitleCase = (str: string): string => {
  // Capitalizes the first letter of every word in a string. \b is word boundry \w is every word
  return str.replace(/\b\w/g, char => char.toUpperCase());
};

export const bytesToKiloBytes = (bytes: number): string => {
  return (bytes / 1000).toFixed(0);
};
