import { definePreset } from '@primeng/themes';
import Aura from '@primeng/themes/aura';

const MyPreset = definePreset(Aura, {
  semantic: {
    colorScheme: {
      light: {
        text: {
          primary: '#0C233C', // content-primary
          secondary: '#666666', // content-secondary
          disabled: '#B2B2B2', // content-disabled
          success: '#269924', // content-utility-success
          warning: '#F1C44D', // content-utility-warning
          error: '#ED2124', // content-utility-error
        },

        primary: {
          50: '#F5F6FA',
          100: '#C9D3F8',
          200: '#1e49e2', // bg-primary-default
          300: '#00338D', // bg-primary-hover
          400: '#0C233C', // bg-primary-darkest
          500: '#1e49e2',
          600: '#1e49e2',
          700: '#00338D',
          800: '#0C233C',
          900: '#0C233C',
          950: '#0C233C',
        },
      },
    },
  },
});

export default MyPreset;
