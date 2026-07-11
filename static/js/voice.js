/**
 * Voice Assistant API - Client Side STT & TTS
 */

class VoiceAssistant {
    constructor() {
        this.recognition = null;
        this.synthesis = window.speechSynthesis;
        this.isListening = false;
        this.speechUtterance = null;
        
        this.initSpeechToText();
    }

    initSpeechToText() {
        // Resolve vendor prefixes
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            console.warn("Speech Recognition API is not supported in this browser.");
            return;
        }

        this.recognition = new SpeechRecognition();
        this.recognition.continuous = true;
        this.recognition.interimResults = true;
        this.recognition.lang = 'en-US'; // Default

        // Hook handlers
        this.recognition.onstart = () => {
            this.isListening = true;
            this.onListeningStateChange(true);
        };

        this.recognition.onerror = (e) => {
            console.error("Speech recognition error:", e);
            this.stopDictation();
        };

        this.recognition.onend = () => {
            this.isListening = false;
            this.onListeningStateChange(false);
        };
    }

    setLanguage(langCode) {
        if (this.recognition) {
            this.recognition.lang = langCode;
        }
    }

    startDictation(onResultCallback) {
        if (!this.recognition) {
            alert("Speech dictation is not supported in this browser. Try Chrome or Edge.");
            return;
        }

        if (this.isListening) return;

        this.recognition.onresult = (event) => {
            let finalTranscript = '';
            let interimTranscript = '';

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    finalTranscript += event.results[i][0].transcript;
                } else {
                    interimTranscript += event.results[i][0].transcript;
                }
            }

            onResultCallback(finalTranscript || interimTranscript, event.results[event.results.length-1].isFinal);
        };

        this.recognition.start();
    }

    stopDictation() {
        if (this.recognition && this.isListening) {
            this.recognition.stop();
        }
    }

    speakText(text, speed = 1.0, onStart = null, onEnd = null) {
        this.stopSpeaking();

        if (!text) return;

        this.speechUtterance = new SpeechSynthesisUtterance(text);
        this.speechUtterance.rate = parseFloat(speed) || 1.0;
        
        // Try to fetch a natural voice if available
        const voices = this.synthesis.getVoices();
        // Prefer natural English voices
        const preferredVoice = voices.find(v => v.name.includes("Google") && v.lang.startsWith("en")) || 
                                voices.find(v => v.lang.startsWith("en"));
        if (preferredVoice) {
            this.speechUtterance.voice = preferredVoice;
        }

        if (onStart) this.speechUtterance.onstart = onStart;
        if (onEnd) {
            this.speechUtterance.onend = onEnd;
            this.speechUtterance.onerror = onEnd;
        }

        this.synthesis.speak(this.speechUtterance);
    }

    stopSpeaking() {
        if (this.synthesis.speaking) {
            this.synthesis.cancel();
        }
    }

    // Callbacks to be overridden by UI instances
    onListeningStateChange(isListening) {}
}

// Instantiate global voice instance
const voiceAssistant = new VoiceAssistant();
