import ReactDOM from 'react-dom/client';
import { MantineProvider } from '@mantine/core';
import { theme } from './theme.tsx';
import './index.css';
import { registerLicense } from '@syncfusion/ej2-base';
import '@mantine/core/styles.css';
import { MsalProvider } from '@azure/msal-react';
import MsalSingleton from './msalSingleton.ts';
import App from './App.tsx';
import packageJson from '../package.json';

const license = import.meta.env.VITE_SYNCFUSION_LICENSE || window._env_.VITE_SYNCFUSION_LICENSE;

document.title = `Document Analyzer - v${packageJson.version}`;
const msalInstance = MsalSingleton.getInstance();

msalInstance.initialize().then(() => {
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <MsalProvider instance={msalInstance.getMsalApp()}>
      <MantineProvider theme={theme}>
        <App />
      </MantineProvider>
    </MsalProvider>,
  );
});

registerLicense(license);
