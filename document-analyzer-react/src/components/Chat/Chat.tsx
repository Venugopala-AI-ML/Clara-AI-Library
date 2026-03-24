import React, { useState, ChangeEvent, KeyboardEvent, useEffect, useCallback, useRef } from 'react';
import { TextInput } from '@mantine/core';
import { UserMessage, AssistantMessage } from './ChatMessages';
import styles from './Chat.module.css';
import { secureFetch } from '@/utils/secureFetch';
import { useParams } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
}

interface MessageDTO {
  message: string;
}

/**
 * Flow of component so far
 * --> User enters message
 * ---> user message gets appended to message[] and sent via post request to backend
 * ---> server responds with result.message containg response
 * ---> new server response message appended to message[]
 * ---> current Message text reset to empty
 * ---> message[] is iterated and displayed
 */
const Chatbox: React.FC = () => {
  //conversation history is not technically saved just updated every request and is stateless"
  const [messages, setMessages] = useState<Message[]>([]);
  const [messageText, setMessageText] = useState('');
  const chatContainerRef = useRef<HTMLDivElement>(null); // Reference to the chat container
  const { ProjectID, runID } = useParams();

  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages]); // Ensure this effect runs when 'messages' changes

  /*when user enters a message, it needs to get sent immediately to backend but
  since state updates are asynchronous, react does not update Messages by the time 
  we are making a post request. So after we update the message in handleSendMessage
  we pass the new value directly here
  */

  const sendMessage = useCallback(async (newMessage: MessageDTO) => {
    setMessageText(''); // Reset input

    try {
      const response = await secureFetch(`${API_URL}/projects/${ProjectID}/runs/${runID}/chat`, {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
        },
        body: JSON.stringify(newMessage),
      });

      if (!response) {
        throw new Error('Response is null');
      }

      if (!response.ok) {
        throw new Error('Network response was not ok');
      }

      if (!response.body) {
        throw new Error('Response body is null');
      }

      // Initialize variables to handle the streaming response
      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let receivedMessage = '';

      // Add an initial assistant message with empty content
      const initialChatCompletion: Message = {
        id: messages.length + 1,
        role: 'assistant',
        content: '',
      };
      setMessages(prev => [...prev, initialChatCompletion]);

      const processStream = async () => {
        while (true) {
          const { done, value } = await reader.read();
          if (done) {
            break;
          }

          // Decode the chunk into a string
          const chunk = decoder.decode(value, { stream: true });
          // Split the chunk into individual JSON strings
          const jsonStrings = splitJSONStrings(chunk);

          // Process each JSON string
          for (const jsonString of jsonStrings) {
            try {
              const obj = JSON.parse(jsonString);

              // Check for the completion signal
              if (obj.choices && obj.choices[0].finish_reason === 'stop') {
                break;
              }

              // Extract and decode the content
              const delta = obj.choices[0].delta;
              if (delta && delta.content) {
                const contentBase64 = delta.content;
                const content = atob(contentBase64); // Base64 decode
                receivedMessage += content;

                // Update the last assistant message with new content
                setMessages(prev => {
                  const updatedMessages = [...prev];
                  updatedMessages[updatedMessages.length - 1] = {
                    ...updatedMessages[updatedMessages.length - 1],
                    content: receivedMessage,
                  };
                  return updatedMessages;
                });
              }
            } catch (e) {
              console.error('Error parsing JSON string:', e);
            }
          }
        }
      };

      await processStream();
    } catch (error) {
      console.error('Error sending message:', error);
    }
  }, []);

  const handleInputChange = (event: ChangeEvent<HTMLInputElement>) => {
    setMessageText(event.target.value);
  };

  function splitJSONStrings(chunk: string) {
    const jsonStrings = [];
    let startIdx = 0;

    while (startIdx < chunk.length) {
      // Find the start of the next JSON object
      const objStartIdx = chunk.indexOf('{', startIdx);
      if (objStartIdx === -1) {
        break;
      }

      let braceCount = 0;
      let inString = false;
      let escape = false;
      let endIdx = -1;

      for (let i = objStartIdx; i < chunk.length; i++) {
        const char = chunk[i];

        if (escape) {
          escape = false;
        } else if (char === '\\') {
          escape = true;
        } else if (char === '"') {
          inString = !inString;
        } else if (!inString) {
          if (char === '{') {
            braceCount++;
          } else if (char === '}') {
            braceCount--;
            if (braceCount === 0) {
              endIdx = i;
              break;
            }
          }
        }
      }

      if (endIdx !== -1) {
        // Extract the JSON string
        const jsonString = chunk.substring(objStartIdx, endIdx + 1);
        jsonStrings.push(jsonString);

        // Update startIdx to search for the next JSON object
        startIdx = endIdx + 1;
      } else {
        // No complete JSON object found in this chunk
        break;
      }
    }

    return jsonStrings;
  }

  const handleSendMessage = () => {
    if (messageText.trim()) {
      const newMessage: Message = { id: messages.length + 1, role: 'user', content: messageText };
      setMessages(prev => [...prev, newMessage]); //set message_history with new usr message
      const newMessageText: MessageDTO = {
        message: btoa(unescape(encodeURIComponent(messageText))),
      };
      sendMessage(newMessageText); // Call sendMessage directly with the new message
    }
  };

  const handleKeyPress = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      handleSendMessage();
    }
  };

  return (
    <div className={`${styles.chat_container} ${styles.open}`}>
      <div
        className={styles.content_container}
        style={{ maxHeight: '45vh' }}
        ref={chatContainerRef}>
        <div className={styles.conversation}>
          {messages.map((message, index) => (
            <div key={index}>
              {message.role === 'user' ? (
                <UserMessage content={message.content} />
              ) : (
                <AssistantMessage content={message.content} />
              )}
            </div>
          ))}
        </div>
      </div>
      <div className={styles.input_box}>
        <TextInput
          value={messageText}
          onChange={handleInputChange}
          onKeyDown={handleKeyPress}
          placeholder="Ask me anything..."
          classNames={{ input: styles.input_root, section: styles.input_section }}
          rightSectionWidth={'200px'}
          rightSection={
            <>
              <span className={`material-symbols-outlined ${styles.input_icon}`}>
                local_library
              </span>
              <span className={`material-symbols-outlined ${styles.input_icon}`}>task</span>
              <span className={`material-symbols-outlined ${styles.input_icon}`}>attach_file</span>
              <span className={`material-symbols-outlined ${styles.input_icon}`}>mic</span>
              <div className={styles.send_button_container} onClick={handleSendMessage}>
                <span className={`material-symbols-outlined ${styles.send_button}`}>send</span>
              </div>
            </>
          }
        />
      </div>
    </div>
  );
};

export default Chatbox;
