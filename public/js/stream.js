/**
 * Stream — handles SSE connection and typewriter text rendering.
 */
class ActivityStream {
  constructor() {
    this.eventSource = null;
    this.listeners = new Map();
    this.reconnectDelay = 1000;
    this.maxReconnectDelay = 30000;
  }

  connect() {
    if (this.eventSource) this.eventSource.close();

    this.eventSource = new EventSource('/api/stream');

    this.eventSource.onopen = () => {
      this.reconnectDelay = 1000;
      this._emit('connected');
    };

    this.eventSource.addEventListener('activity', (e) => {
      try {
        const data = JSON.parse(e.data);
        this._emit('activity', data);
      } catch (err) {
        console.error('Failed to parse activity:', err);
      }
    });

    this.eventSource.addEventListener('agent_state', (e) => {
      try {
        const data = JSON.parse(e.data);
        this._emit('agent_state', data);
      } catch (err) {
        console.error('Failed to parse agent state:', err);
      }
    });

    this.eventSource.addEventListener('thinking', (e) => {
      try {
        const data = JSON.parse(e.data);
        this._emit('thinking', data);
      } catch (err) {
        console.error('Failed to parse thinking:', err);
      }
    });

    this.eventSource.addEventListener('heartbeat', () => {
      this._emit('heartbeat');
    });

    this.eventSource.onerror = () => {
      this._emit('disconnected');
      this.eventSource.close();
      setTimeout(() => this.connect(), this.reconnectDelay);
      this.reconnectDelay = Math.min(this.reconnectDelay * 2, this.maxReconnectDelay);
    };
  }

  disconnect() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
  }

  on(event, callback) {
    if (!this.listeners.has(event)) this.listeners.set(event, []);
    this.listeners.get(event).push(callback);
    return this;
  }

  _emit(event, data) {
    const callbacks = this.listeners.get(event) || [];
    callbacks.forEach(cb => cb(data));
  }
}

/**
 * Typewriter — renders text character by character with variable speed.
 */
class Typewriter {
  constructor(element, options = {}) {
    this.el = element;
    this.speed = options.speed || 18;
    this.variance = options.variance || 12;
    this.cursor = null;
    this.queue = '';
    this.isTyping = false;
    this.onComplete = options.onComplete || null;
  }

  type(text) {
    this.queue += text;
    if (!this.isTyping) this._processQueue();
  }

  _processQueue() {
    if (!this.queue.length) {
      this.isTyping = false;
      this._removeCursor();
      if (this.onComplete) this.onComplete();
      return;
    }

    this.isTyping = true;
    this._ensureCursor();

    const char = this.queue[0];
    this.queue = this.queue.slice(1);

    // Insert character before cursor
    const textNode = document.createTextNode(char);
    this.el.insertBefore(textNode, this.cursor);

    // Variable delay — slower for punctuation, faster for spaces
    let delay = this.speed + (Math.random() * this.variance);
    if ('.!?'.includes(char)) delay *= 4;
    else if (',;:'.includes(char)) delay *= 2;
    else if (char === ' ') delay *= 0.5;

    setTimeout(() => this._processQueue(), delay);
  }

  _ensureCursor() {
    if (this.cursor) return;
    this.cursor = document.createElement('span');
    this.cursor.className = 'cursor';
    this.el.appendChild(this.cursor);
  }

  _removeCursor() {
    if (this.cursor) {
      // Fade out cursor
      this.cursor.style.transition = 'opacity 0.5s';
      this.cursor.style.opacity = '0';
      setTimeout(() => this.cursor?.remove(), 500);
      this.cursor = null;
    }
  }

  complete() {
    if (this.queue) {
      const textNode = document.createTextNode(this.queue);
      if (this.cursor) {
        this.el.insertBefore(textNode, this.cursor);
      } else {
        this.el.appendChild(textNode);
      }
      this.queue = '';
    }
    this._removeCursor();
    this.isTyping = false;
    if (this.onComplete) this.onComplete();
  }
}

// Export for use in app.js
window.ActivityStream = ActivityStream;
window.Typewriter = Typewriter;
