const config = {
  apiUrl: import.meta.env.VITE_API_URL || window._env_.VITE_API_URL,
  wsUrl: import.meta.env.VITE_WS_URL || window._env_.VITE_WS_URL,
  ssoClientId: import.meta.env.VITE_SSO_CLIENT_ID || window._env_.VITE_SSO_CLIENT_ID,
  ssoSubdomain: import.meta.env.VITE_SSO_SUBDOMAIN || window._env_.VITE_SSO_SUBDOMAIN,
  ssoRedirectUri: import.meta.env.VITE_SSO_REDIRECT_URI || window._env_.VITE_SSO_REDIRECT_URI,
};

export default config;
