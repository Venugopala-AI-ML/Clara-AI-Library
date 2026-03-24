import React from 'react';
import { NotificationCard } from './NotificationCard';
import styles from './NotificationContainer.module.css';

export interface INotification {
  id: number;
  title: string;
  message: string;
  type: 'success' | 'warning' | 'danger' | 'info';
  sticky: boolean;
}

interface INotificationContainerProps {
  notifications: INotification[];
  removeNotification: (id: number) => void;
}

export const NotificationContainer: React.FC<INotificationContainerProps> = ({
  notifications,
  removeNotification,
}) => {
  return (
    <div className={styles.notification_container}>
      {notifications.map(notification => (
        <NotificationCard key={notification.id} data={notification} onRemove={removeNotification} />
      ))}
    </div>
  );
};
