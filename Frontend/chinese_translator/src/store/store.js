import { defineStore } from "pinia";
import axios from "axios";

export const stateStore = defineStore("stateStore", {
  state: () => {
    return {
      user: null,
      documents: [],
      documentsLoaded: false,
      activeDocumentId: null,
    };
  },
  getters: {
    getDocumentById: (state) => (id) => {
      const doc = state.documents.find((doc) => doc.id === id);
      return doc;
    },
  },
  actions: {
    createNewDocument(doc) {
      this.documents.unshift(doc);
    },

    async fetchDocuments(userId) {
      this.documentsLoaded = false;
      try {
        const response = await axios.get("http://127.0.0.1:8000/get-documents", {
          params: { user_id: userId },
        });

        this.documents = response.data.map((document) => ({
          ...document,
          images: document.images ?? [],
          extracted_text: document.extracted_text ?? [],
          flashcard_words: document.flashcard_words ?? [],
        }));

        return this.documents;
      } finally {
        this.documentsLoaded = true;
      }
    },
  },
});
