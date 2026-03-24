// mantineTheme.ts
import { createTheme, MantineColorsTuple } from '@mantine/core';

// Success colors
const Success: MantineColorsTuple = [
  '#E6F4E5', // Success-0
  '#9CD298', // Success-10
  '#53B54F', // Success-20
  '#269924', // Success-30
  '#178718', // Success-40
  '#01770B', // Success-50
  '#01770B', // duplicate Success-50
  '#01770B', // duplicate Success-50
  '#01770B', // duplicate Success-50
  '#01770B', // duplicate Success-50
];

// Warning colors
const Warning: MantineColorsTuple = [
  '#FDF5E0', // Warning-0
  '#F9E5B1', // Warning-10
  '#F5D47F', // Warning-20
  '#F1C44D', // Warning-30
  '#EEB82A', // Warning-40
  '#A66300', // Warning-50
  '#A66300', // duplicate Warning-50
  '#A66300', // duplicate Warning-50
  '#A66300', // duplicate Warning-50
  '#A66300', // duplicate Warning-50
];

// Error colors
const Error: MantineColorsTuple = [
  '#FFEAED', // Error-0
  '#F69594', // Error-10
  '#FC2F23', // Error-20
  '#ED2124', // Error-30
  '#DB101F', // Error-40
  '#CE0017', // Error-50
  '#CE0017', // duplicate Error-50
  '#CE0017', // duplicate Error-50
  '#CE0017', // duplicate Error-50
  '#CE0017', // duplicate Error-50
];

const Neutral: MantineColorsTuple = [
  '#FFFFFF', // neutral 0
  '#FBFBFB', // neutral 10
  '#F6F6F6', // neutral 20
  '#E5E5E5', // neutral 30
  '#B2B2B2', // neutral 40
  '#989898', // neutral 50
  '#666666', // neutral 60
  '#333333', // neutral 70
  '#333333', // repeat neutral 70 for 9th value
  '#333333', // repeat neutral 70 for 10th value
];
// Combined colors
const Green: MantineColorsTuple = [
  '#63EBDA', // light green
  '#63EBDA', // light green
  '#00C0AE', // green
  '#00C0AE', // green
  '#098E7E', // dark green
  '#098E7E', // dark green
  '#098E7E', // dark green
  '#098E7E', // dark green
  '#098E7E', // dark green
  '#098E7E', // dark green
];

const Purple: MantineColorsTuple = [
  '#B497FF', // light purple
  '#B497FF', // light purple
  '#7213EA', // purple
  '#7213EA', // purple
  '#510DBC', // dark purple
  '#510DBC', // dark purple
  '#510DBC', // dark purple
  '#510DBC', // dark purple
  '#510DBC', // dark purple
  '#510DBC', // dark purple
];

const Blue: MantineColorsTuple = [
  '#ACEAFF', // light blue
  '#ACEAFF', // light blue
  '#76D2FF', // blue
  '#76D2FF', // blue
  '#00B8F5', // pacific blue (dark)
  '#00B8F5', // pacific blue
  '#00B8F5', // pacific blue
  '#00B8F5', // pacific blue
  '#00B8F5', // pacific blue
  '#00B8F5', // pacific blue
];

const Pink: MantineColorsTuple = [
  '#FFA3DA', // light pink
  '#FFA3DA', // light pink
  '#FD349C', // pink
  '#FD349C', // pink
  '#AB0D82', // dark pink
  '#AB0D82', // dark pink
  '#AB0D82', // dark pink
  '#AB0D82', // dark pink
  '#AB0D82', // dark pink
  '#AB0D82', // dark pink
];

const DarkBlue: MantineColorsTuple = [
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
  '#94a8d0',
];

const KPMGBlue: MantineColorsTuple = [
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
  '#00338D',
];

const CobaltBlue: MantineColorsTuple = [
  '#F5F6FA', //cobalt-10
  '#F5F6FA',
  '#C9D3F8', //cobalt-30
  '#C9D3F8',
  '#1E49E2', // cobalt blue
  '#1E49E2',
  '#1E49E2',
  '#1E49E2',
  '#1E49E2',
  '#1E49E2',
];

export const theme: ReturnType<typeof createTheme> = createTheme({
  colors: {
    DarkBlue,
    KPMGBlue,
    CobaltBlue,
    Green,
    Purple,
    Blue,
    Pink,
    Neutral,
    Success,
    Warning,
    Error,
  },
  cursorType: 'pointer',
  fontFamily: 'Open Sans',
});
