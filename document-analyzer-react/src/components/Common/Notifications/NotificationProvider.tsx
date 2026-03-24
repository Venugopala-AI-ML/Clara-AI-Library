import React, { useState, createContext, useContext, ReactNode } from 'react';
import { INotification } from './NotificationContainer';
import { NotificationContainer } from './NotificationContainer';
interface NotificationProviderProps {
  children: ReactNode;
}
interface NotificationContextType {
  addNotification: (notification: Omit<INotification, 'id'>) => void;
  removeNotification: (id: number) => void;
}
let notificationCounter = 0;
const NotificationContext = createContext<NotificationContextType | null>(null);

export const useNotification = (): NotificationContextType => {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotification must be used within a NotificationProvider');
  }
  return context;
};

export const NotificationProvider: React.FC<NotificationProviderProps> = ({ children }) => {
  const [notifications, setNotifications] = useState<INotification[]>([]);

  const addNotification = (notification: Omit<INotification, 'id'>): void => {
    const id = Date.now() * 1000 + (notificationCounter++ % 1000);
    setNotifications(prev => [...prev, { ...notification, id }]);

    if (!notification.sticky) {
      setTimeout(() => {
        removeNotification(id);
      }, 5000);
    }
  };

  const removeNotification = (id: number): void => {
    setNotifications(prev => prev.filter(notification => notification.id !== id));
  };

  const notificationContextValue: NotificationContextType = {
    addNotification,
    removeNotification,
  };

  return (
    <NotificationContext.Provider value={notificationContextValue}>
      {children}
      <NotificationContainer
        notifications={notifications}
        removeNotification={removeNotification}
      />
    </NotificationContext.Provider>
  );
};
