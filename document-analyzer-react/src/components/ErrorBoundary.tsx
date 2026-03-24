import { useRouteError } from 'react-router-dom';
import { loginRequest } from '@/authConfig';
import MsalSingleton from '@/msalSingleton';
import { InteractionRequiredAuthError } from '@azure/msal-browser';
import { useEffect, useRef } from 'react';
import { useNotification } from './Common/Notifications/NotificationProvider';

const ErrorBoundary = (): JSX.Element => {
  const routeError = useRouteError();
  const hasNotifiedRef = useRef(false); // Ref to track notification status
  const { addNotification } = useNotification(); // Use the hook to access addNotification

  useEffect(() => {
    if (routeError && !hasNotifiedRef.current) {
      let errorMessage = 'An unexpected error occurred.';

      if (routeError instanceof InteractionRequiredAuthError) {
        // Handle authentication error
        const msalInstance = MsalSingleton.getInstance();
        msalInstance
          .getMsalApp()
          .loginRedirect({ ...loginRequest, prompt: 'select_account' })
          .catch(console.error);

        addNotification({
          title: 'Authentication Required',
          message: 'Please log in to continue.',
          type: 'info',
          sticky: true,
        });

        hasNotifiedRef.current = true; // Mark as notified
        return;
      }

      // Check if routeError is an Error instance
      if (routeError instanceof Error) {
        errorMessage = routeError.message;
      }
      // Check if routeError is a string
      else if (typeof routeError === 'string') {
        errorMessage = routeError;
      }
      // Check if routeError has an 'error' property that's an Error
      else if (isErrorWithMessage(routeError)) {
        errorMessage = routeError.error.message;
      }
      // Handle other types of errors
      else {
        errorMessage = JSON.stringify(routeError);
      }

      // Display the error notification
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });

      hasNotifiedRef.current = true; // Mark as notified
    }
  }, [routeError, addNotification]); // Add addNotification to the dependency array

  // Optionally, you can render a fallback UI
  return (
    <div>
      <h1>Oops! An error occurred.</h1>
    </div>
  );
};

// Type guard to check if routeError has an 'error' property that's an Error
function isErrorWithMessage(error: any): error is { error: Error } {
  return error && typeof error === 'object' && 'error' in error && error.error instanceof Error;
}

export default ErrorBoundary;
