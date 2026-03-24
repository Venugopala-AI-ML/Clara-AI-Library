import { Injectable, NgZone } from '@angular/core';
import { Subject } from 'rxjs';

declare var webkitSpeechRecognition: any;

@Injectable({
  providedIn: 'root'
})
export class VoiceRecognitionService {

  recognition = new webkitSpeechRecognition();
  isStoppedSpeechRecog = false;
  isPausedSpeechRecog = false;
  public text = '';
  private tempWords: string = '';
  private voiceToTextSubject: Subject<string> = new Subject();
  private languageIdentifierSubject: Subject<string> = new Subject();

  constructor(private ngZone: NgZone) { }

  speechInput() {
    return this.voiceToTextSubject.asObservable();
  }

  languageIdentifier() {
    return this.languageIdentifierSubject.asObservable();
  }

  init(language: string = 'en-US') {
    this.recognition.interimResults = true;
    this.recognition.lang = language;
    this.recognition.addEventListener('result', this.handleResult);
    this.recognition.addEventListener('end', this.handleEnd);
    this.recognition.addEventListener('error', this.handleError);
  }

  private handleResult = (event: any) => {
    const transcript = Array.from(event.results)
      .map((result: any) => result[0])
      .map((result) => result.transcript)
      .join('');
    this.tempWords = transcript;
    this.ngZone.run(() => {
      this.voiceToTextSubject.next(this.text + transcript);
    });
  };

  private handleEnd = () => {
    if (this.isStoppedSpeechRecog) {
      this.recognition.stop();
    } else if (!this.isPausedSpeechRecog) {
      this.wordConcat();
      this.recognition.start();
    }
    this.ngZone.run(() => {
      this.voiceToTextSubject.next(this.text);
    });
  };

  private handleError = (event: any) => {
    if (event.error !== 'no-speech') {
      console.error('Speech Recognition Error', event);
    }
  };

  start() {
    if (this.isPausedSpeechRecog) {
      this.isPausedSpeechRecog = false;
    } else {
      this.text = ''; // Clear the text if it's a new recording
    }
    this.isStoppedSpeechRecog = false;
    this.recognition.start();
    this.languageIdentifierSubject.next(this.recognition.lang);
  }

  stop() {
    this.isStoppedSpeechRecog = true;
    this.isPausedSpeechRecog = false;
    this.wordConcat();
    this.recognition.stop();
  }

  pause() {
    this.isStoppedSpeechRecog = false;
    this.isPausedSpeechRecog = true;
    this.recognition.stop();
  }

  wordConcat() {
    if (this.tempWords.length) {
      this.text = this.text + ' ' + this.tempWords;
      this.tempWords = '';
    }
  }

  reinitialize(language: string) {
    this.stop();
    this.recognition.removeEventListener('result', this.handleResult);
    this.recognition.removeEventListener('end', this.handleEnd);
    this.recognition.removeEventListener('error', this.handleError);
    setTimeout(() => {
      this.init(language);
    }, 1000);
  }
}

