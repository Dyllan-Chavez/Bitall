import { api, currentUser } from './api.js';
import { session } from './session.js';
import { $, el, errorText, message } from './ui.js';

let request;
let owner;
const history = [];
const buyerQuestions = ['¿Cómo encuentro un producto cerca?', '¿Cómo hago un pedido?', '¿Dónde veo mis pedidos?'];
const sellerQuestions = ['¿Cómo publico un producto?', '¿Qué productos tengo agotados?', '¿Cómo gestiono mis pedidos?'];

export function closeAssistant() {
  const dialog = $('assistant-dialog');
  if (dialog.open) dialog.close();
}

export function resetAssistant() {
  closeAssistant();
  request?.abort();
  request = null;
  owner = null;
  history.length = 0;
  const log = $('assistant-log');
  log.replaceChildren(log.firstElementChild);
  const form = $('assistant-form');
  form.reset();
  form.querySelector('button').disabled = false;
  message($('assistant-feedback'), '');
}

export function bindAssistant() {
  const dialog = $('assistant-dialog');
  const opener = $('assistant-open');
  const form = $('assistant-form');
  const field = $('assistant-question');
  const button = form.querySelector('button');
  const feedback = $('assistant-feedback');
  const log = $('assistant-log');
  const suggestions = $('assistant-suggestions');
  const append = (text, role) => {
    const row = el('p', { class: role }, text);
    log.append(row);
    log.scrollTop = log.scrollHeight;
    return row;
  };
  opener.addEventListener('click', () => {
    const uid = currentUser()?.uid;
    if (owner !== uid) {
      resetAssistant();
      owner = uid;
    }
    const questions = session?.permisos.vendedor ? sellerQuestions : buyerQuestions;
    suggestions.replaceChildren(...questions.map(question => el('button', {
      type: 'button', onclick: () => {
        if (request) return;
        field.value = question;
        form.requestSubmit();
      },
    }, question)));
    suggestions.hidden = history.length > 0;
    dialog.showModal();
  });
  $('assistant-close').addEventListener('click', closeAssistant);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const question = field.value.trim();
    if (!question || request) return;
    const pending = new AbortController();
    request = pending;
    const row = append(question, 'assistant-question');
    field.value = '';
    button.disabled = true;
    message(feedback, 'El asistente está respondiendo…');
    try {
      const data = await api('/asistente', {
        method: 'POST', body: { pregunta: question, historial: history }, signal: pending.signal,
      });
      if (request !== pending) return;
      append(data.respuesta, 'assistant-reply');
      suggestions.hidden = true;
      history.push({ rol: 'usuario', texto: question }, { rol: 'asistente', texto: data.respuesta.slice(0, 1200) });
      if (history.length > 6) history.splice(0, 2);
      message(feedback, '');
    } catch (error) {
      if (request !== pending) return;
      row.remove();
      if (!field.value) field.value = question;
      message(feedback, errorText(error), true);
    } finally {
      if (request === pending) {
        request = null;
        button.disabled = false;
      }
    }
  });
}
