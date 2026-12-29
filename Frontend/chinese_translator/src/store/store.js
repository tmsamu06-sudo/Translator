import { defineStore } from "pinia";
import axios from "axios";

function normalizeImage(image) {
  const preview = typeof image === "string" ? { url: image } : image;
  const url = preview.url ?? preview.image_url;

  if (!/^\\?x[0-9a-f]+$/i.test(url)) return { ...preview, url };

  const hex = url.slice(url.startsWith("\\") ? 2 : 1);
  if (hex.length % 2) return { ...preview, url: null };

  const bytes = new Uint8Array(hex.length / 2);
  for (let i = 0; i < bytes.length; i++) {
    bytes[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  }

  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  }
  const signature = hex.slice(0, 8).toLowerCase();
  const mime =
    {
      "89504e47": "image/png",
      47494638: "image/gif",
      52494646: "image/webp",
    }[signature] ?? "image/jpeg";
  return { id: preview.id, url: `data:${mime};base64,${btoa(binary)}` };
}

export const stateStore = defineStore("stateStore", {
  state: () => {
    return {
      user: null,
      documents: [],
      documentsLoaded: false,
      documentsLoadFailed: false,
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

    updateDocument(documentId, patch) {
      const index = this.documents.findIndex(
        (document) => document.id === documentId,
      );
      if (index === -1) return;
      this.documents[index] = {
        ...this.documents[index],
        ...patch,
      };
    },

    async fetchDocuments(userId) {
      const user = this.user;
      this.documentsLoaded = false;
      this.documentsLoadFailed = false;
      try {
        const response = await axios.get(
          "http://127.0.0.1:8000/get-documents",
          {
            params: { user_id: userId },
          },
        );

        if (this.user !== user) return;
        this.documents = response.data.map((document) => ({
          ...document,
          images: (document.images ?? []).map(normalizeImage),
          extracted_text: document.extracted_text ?? [],
          flashcard_words: document.flashcard_words ?? [],
        }));

        return this.documents;
      } catch (error) {
        if (this.user === user) this.documentsLoadFailed = true;
        throw error;
      } finally {
        if (this.user === user) this.documentsLoaded = true;
      }
    },
  },
});
