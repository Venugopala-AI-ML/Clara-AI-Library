import { webSocket, WebSocketSubject } from 'rxjs/webSocket';
import { timer, Observable } from 'rxjs';
import { retry, tap } from 'rxjs/operators';
import { v4 as uuid4 } from 'uuid';

const WS_URL = import.meta.env.VITE_WS_URL || window._env_.VITE_WS_URL;
const MAX_RECONNECT_ATTEMPTS = 5;
const RECONNECT_DELAY_MS = 3000;

class WebSocketService {
  private webSocketSubject?: WebSocketSubject<any>;
  private messageStream$: Observable<any>;
  private clientId: string;
  private reconnectAttempts = 0;

  constructor() {
    this.clientId = uuid4();

    this.messageStream$ = new Observable();
    this.connect();
  }

  private connect() {
    this.webSocketSubject = webSocket({
      url: `${WS_URL}/${this.clientId}`,
      openObserver: {
        next: () => {
          this.reconnectAttempts = 0; // Reset reconnect attempts on successful connection
        },
      },
      deserializer: ({ data }) => {
        const parsedData = JSON.parse(data);

        // Transform parsed data as needed
        if (parsedData.processing_status && typeof parsedData.processing_status === 'string') {
          parsedData.processing_status = JSON.parse(parsedData.processing_status);
        }
        if (
          parsedData.document_processing_status_percent &&
          typeof parsedData.document_processing_status_percent === 'string'
        ) {
          parsedData.document_processing_status_percent = JSON.parse(
            parsedData.document_processing_status_percent,
          );
        }

        return parsedData;
      },
      closeObserver: {
        next: () => {},
      },
    });

    this.messageStream$ = this.webSocketSubject.asObservable().pipe(
      retry({
        count: MAX_RECONNECT_ATTEMPTS,
        delay: () => {
          this.reconnectAttempts++;
          return timer(RECONNECT_DELAY_MS);
        },
      }),
      tap({
        error: error => {
          console.error('WebSocket reconnection failed after maximum attempts', error);
        },
      }),
    );
  }

  getProcessingStatusSubject(): Observable<any> {
    return this.messageStream$;
  }

  getSocketUrl(): string {
    return `${WS_URL}/${this.clientId}`;
  }
}
const websocketService = new WebSocketService();
export default websocketService;
