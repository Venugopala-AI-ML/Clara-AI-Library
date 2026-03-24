import React, { useEffect, useRef } from 'react';
import styles from './NotificationCard.module.css';
import { CircleCheck, Info, TriangleAlert, CircleX } from 'lucide-react';

interface INotification {
  id: number;
  title: string;
  message: string;
  type: 'success' | 'warning' | 'danger' | 'info';
  sticky: boolean;
}

interface INotificationCardProps {
  data: INotification;
  onRemove: (id: number) => void;
}

export const NotificationCard: React.FC<INotificationCardProps> = ({ data, onRemove }) => {
  const cardRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (cardRef.current) {
      cardRef.current.classList.add('slide_in');
    }

    if (!data.sticky) {
      const timeout = setTimeout(() => {
        onCloseHandler();
      }, 5000); // 5 Seconds

      return () => clearTimeout(timeout);
    }
  }, [data.sticky]);

  const onCloseHandler = () => {
    onRemove(data.id);
  };

  const getCardStyle = () => {
    switch (data.type) {
      case 'success':
        return styles.success_card;
      case 'warning':
        return styles.warning_card;
      case 'danger':
        return styles.danger_card;
      case 'info':
        return styles.info_card;
      default:
        return '';
    }
  };

  const getCardIcon = () => {
    switch (data.type) {
      case 'success':
        return <CircleCheck size={16.667} color="#178718" />;
      case 'warning':
        return <TriangleAlert size={16.667} color="#EEB82A" />;
      case 'danger':
        return <CircleX size={16.667} color="#DB101F" />;
      case 'info':
        return <Info size={16.667} color="#1E49E2" />;
      default:
        return null;
    }
  };

  return (
    <div ref={cardRef} className={`${styles.notification_container} ${getCardStyle()}`}>
      <div className={styles.card_content_container}>
        <div className={styles.card_icon_container}>{getCardIcon()}</div>
        <div className={styles.card_body}>
          <span className={styles.card_title}>{data.title}</span>
          {data.message}
        </div>
      </div>

      <div className={styles.close_btn} onClick={onCloseHandler}>
        <h6>Dismiss</h6>
      </div>
    </div>
  );
};
