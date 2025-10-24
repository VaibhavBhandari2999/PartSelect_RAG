// src/utils/parseEnvelope.js

const looksLikeEnvelope = (o) => {
    return o && typeof o === 'object' &&
      typeof o.version === 'string' &&
      typeof o.intent === 'string' &&
      typeof o.status === 'string';
  };
  
  export function tryParseEnvelope(maybeString) {
    if (!maybeString || typeof maybeString !== 'string') return null;
    try {
      const obj = JSON.parse(maybeString);
      return looksLikeEnvelope(obj) ? obj : null;
    } catch {
      return null;
    }
  }