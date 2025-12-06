import { useState, useRef } from 'react';
import { useImmer } from 'use-immer';
import api from '@/api';
import { parseSSEStream } from '@/utils';
import ChatMessages from '@/components/ChatMessages';
import ChatInput from '@/components/ChatInput';

function Chatbot() {
  const chatIdRef = useRef(null);
  const [messages, setMessages] = useImmer([]);
  const [newMessage, setNewMessage] = useState('');

  const isLoading = messages.length && messages[messages.length - 1].loading;

  async function submitNewMessage() {
    const trimmedMessage = newMessage.trim();
    if (!trimmedMessage || isLoading) return;

    setMessages(draft => [...draft,
      { role: 'user', content: trimmedMessage },
      { role: 'assistant', content: '', loading: true }
    ]);
    setNewMessage('');

    try {
      // Create chat if first message
      if (!chatIdRef.current) {
        const { id } = await api.createChat();
        chatIdRef.current = id; // store immediately, no async lag
      }

      const stream = await api.sendChatMessage(chatIdRef.current, trimmedMessage);

      for await (const chunk of parseSSEStream(stream)) {
        if (chunk === '[DONE]') break;
        
        try {
          const parsed = JSON.parse(chunk);
          setMessages(draft => {
            draft[draft.length - 1].content += parsed.content || '';
          });
        } catch (e) {
          console.error('Failed to parse chunk:', chunk, e);
        }
      }

      setMessages(draft => {
        draft[draft.length - 1].loading = false;
      });

    } catch (err) {
      console.error(err);
      setMessages(draft => {
        draft[draft.length - 1].loading = false;
        draft[draft.length - 1].error = true;
      });
    }
  }

  return (
    <div className='relative grow flex flex-col gap-6 pt-6'>
      {messages.length === 0 && (
        <div className='mt-3 text-xl'>
          <p>👋 Welcome!</p>
        </div>
      )}
      <ChatMessages messages={messages} isLoading={isLoading} />
      <ChatInput
        newMessage={newMessage}
        isLoading={isLoading}
        setNewMessage={setNewMessage}
        submitNewMessage={submitNewMessage}
      />
    </div>
  );
}

export default Chatbot;
