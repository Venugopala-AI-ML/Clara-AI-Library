import { Text } from '@mantine/core';
import styles from './Chat.module.css';
import awesome from '../../assets/auto_awesome.svg';

interface MessageProps {
  content: string;
}

export const UserMessage: React.FC<MessageProps> = ({ content }) => {
  return (
    <div className={`${styles.message_container} ${styles.user}`}>
      <div className={styles.user_message} style={{ alignSelf: 'end' }}>
        <Text>{content}</Text>
      </div>
      <span className={`material-symbols-outlined ${styles.chat_icon}`}>person</span>
    </div>
  );
};

export const AssistantMessage: React.FC<MessageProps> = ({ content }) => {
  return (
    <div className={styles.message_container}>
      <img src={awesome} className={styles.chat_svg} alt="awesome" />
      <div className={styles.assistant_message} style={{ alignSelf: 'start' }}>
        <Text>{content}</Text>
      </div>
    </div>
  );
};
