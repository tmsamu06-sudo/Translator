<script setup>
import DocumentLandscape from "../components/DocumentLandscape.vue";
import { stateStore } from "../store/store";
import { useRouter } from "vue-router";
import { computed, ref, watch } from "vue";
import axios from "axios";

const store = stateStore();
const router = useRouter();
const documentsLoadError = ref("");

watch(
  () => store.user?.id,
  async (userId) => {
    if (userId == null) return;

    try {
      await store.fetchDocuments(userId);
      documentsLoadError.value = "";
    } catch (error) {
      documentsLoadError.value =
        "Could not load documents. Start the backend and try again.";
      console.error("Could not fetch documents:", error);
    }
  },
  { immediate: true },
);

const search = ref("");
const query = computed(() => search.value.trim().toLowerCase());

const lastOpened = (doc) => {
  const timestamp = Date.parse(doc.last_opened);
  return Number.isFinite(timestamp) ? timestamp : -Infinity;
};
const orderedDocs = computed(() =>
  [...store.documents].sort((a, b) => lastOpened(b) - lastOpened(a)),
);

const featured = computed(() => {
  const latest = orderedDocs.value[0];
  return !query.value && latest && Number.isFinite(lastOpened(latest)) ? latest : null;
});

const visibleDocs = computed(() => {
  if (!query.value) return orderedDocs.value;

  return orderedDocs.value.filter((doc) =>
    doc.title.toLowerCase().includes(query.value),
  );
});

const pageCount = (doc) =>
  doc.images.length === 1 ? "1 page" : doc.images.length + " pages";

const formatLastOpened = (value) => {
  if (!value) return "Not opened yet";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Not opened yet";

  return date.toLocaleString("hu-HU", {
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
};

const createNewDoc = async () => {
  const doc = {
    title: "Document " + (store.documents.length + 1),
    user_id: store.user.id,
    last_opened: new Date().toISOString(),
  };

  try {
    const response = await axios.post(
      "http://127.0.0.1:8000/create-document",
      doc,
    );

    let created_document = response.data.doc;
    const document = {
      id: created_document.id,
      user_id: created_document.user_id,
      title: created_document.title,
      last_opened: created_document.last_opened,
      flashcards_last_opened: created_document.flashcards_last_opened,
      images: [],
      extracted_text: [],
      flashcard_words: [],
    };

    store.createNewDocument(document);

    router.push(`/documents/${document.id}`);
  } catch (error) {
    console.log(error);
  }
};

const openDocument = (index) => {
  router.push(`/documents/${index}`);
};

const deleteDialog = ref(null);
const selectedDoc = ref(null);
const deleting = ref(false);
const deleteError = ref("");

function confirmDelete(doc) {
  selectedDoc.value = doc;
  deleteError.value = "";
  deleteDialog.value.showModal();
}

const deleteDoc = async () => {
  const document = selectedDoc.value;
  if (!document || deleting.value) return;
  deleting.value = true;
  deleteError.value = "";
  try {
    await axios.delete(`http://127.0.0.1:8000/delete-document/${document.id}`, {
      params: { user_id: store.user.id },
    });
    store.documents = store.documents.filter((item) => item.id !== document.id);
    deleteDialog.value?.close();
  } catch (error) {
    deleteError.value = "Could not delete this document. Please try again.";
    console.error("Could not delete document:", error);
  } finally {
    deleting.value = false;
  }
};
</script>

<template>
  <main>
    <div class="heading">
      <h1>Documents</h1>
      <div class="actions">
        <input v-model="search" type="search" placeholder="Search by title" aria-label="Search by title" />
        <button class="new" @click="createNewDoc">＋ New document</button>
      </div>
    </div>
    <p v-if="documentsLoadError" role="alert">{{ documentsLoadError }}</p>

    <article v-if="featured" class="hero">
      <DocumentLandscape featured />
      <div class="intro">
        <p class="label">Continue reading</p>
        <h2 :title="featured.title">{{ featured.title }}</h2>
        <p class="metadata">
          {{ pageCount(featured) }} · {{ formatLastOpened(featured.last_opened) }}
        </p>
        <button class="open" @click="openDocument(featured.id)">
          Open document <span aria-hidden="true">→</span>
        </button>
      </div>
      <button class="delete" :aria-label="'Delete ' + featured.title" @click="confirmDelete(featured)">
        <svg aria-hidden="true"><use href="#delete-document" /></svg>
      </button>
    </article>

    <h2 v-if="featured">All documents</h2>
    <div v-if="visibleDocs.length" class="grid">
      <article v-for="(doc, index) in visibleDocs" :key="doc.id" class="tile">
        <button class="document" :title="doc.title" @click="openDocument(doc.id)">
          <span class="cover">
            <DocumentLandscape :mirrored="index % 2 === 0" />
            <span class="cover-title" aria-hidden="true">{{ doc.title }}</span>
            <span class="badge">{{ pageCount(doc) }}</span>
          </span>
          <span class="title">{{ doc.title }}</span>
          <span class="metadata">{{ formatLastOpened(doc.last_opened) }}</span>
        </button>
        <button class="delete" :aria-label="'Delete ' + doc.title" @click="confirmDelete(doc)">
          <svg aria-hidden="true"><use href="#delete-document" /></svg>
        </button>
      </article>
    </div>
    <p v-else-if="!featured && !documentsLoadError" class="empty" role="status">
      {{ !store.documentsLoaded ? "Loading documents…" : query ? "No matching documents" : "No documents yet" }}
    </p>
    <dialog ref="deleteDialog" aria-labelledby="delete-title" aria-describedby="delete-description"
      @cancel="deleting && $event.preventDefault()" @close="selectedDoc = null">
      <h2 id="delete-title">Delete document?</h2>
      <p id="delete-description">
        “<strong>{{ selectedDoc?.title }}</strong>” will be permanently deleted.
      </p>
      <p v-if="deleteError" role="alert">{{ deleteError }}</p>
      <div class="actions">
        <button autofocus :disabled="deleting" @click="deleteDialog.close()">Cancel</button>
        <button class="confirm-delete" :disabled="deleting" @click="deleteDoc">
          {{ deleting ? "Deleting…" : "Delete" }}
        </button>
      </div>
    </dialog>
    <svg width="0" height="0" aria-hidden="true">
      <symbol id="delete-document" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6m4-6v6" />
      </symbol>
    </svg>
  </main>
</template>

<style scoped>
main {
  width: min(1080px, 92%);
  margin: 38px auto;
  color: #152540;
  line-height: 1.45;
}

.heading, .actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.heading {
  justify-content: space-between;
  margin-bottom: 25px;
}

h1 {
  font-size: 32px;
  letter-spacing: -1.3px;
}

h2 {
  margin: 25px 0 14px;
  font-size: 19px;
  letter-spacing: -0.4px;
}

button, input {
  border: 0;
  border-radius: 10px;
  font-size: 14px;
  color: inherit;
}

button {
  background: transparent;
  font-weight: 600;
  cursor: pointer;
}

button:focus-visible {
  outline: 3px solid #82b0ff;
  outline-offset: 3px;
}

input, .new, .open {
  padding: 12px 16px;
  white-space: nowrap;
}

input {
  min-width: 0;
  width: 214px;
  background: #f8fafd;
  border: 1px solid #dfe7f2;
}

.new {
  background: #245cff;
  color: white;
}

.new:hover, .open:hover {
  filter: brightness(.94);
}

.hero {
  position: relative;
  overflow: hidden;
  padding: 32px 40px;
  background: #15387d;
  color: white;
  border-radius: 18px;
}

.intro {
  position: relative;
  width: 58%;
}

.label {
  font-size: 11px;
  letter-spacing: 1.6px;
  text-transform: uppercase;
  font-weight: 700;
}

.hero h2 {
  margin: 9px 0 4px;
  font-size: 38px;
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.metadata {
  font-size: 13px;
  color: #63748f;
  font-weight: 400;
}

.hero .metadata {
  color: #dbe8ff;
}

.open {
  color: #163f9c;
  background: white;
  margin-top: 24px;
}

.open span {
  margin-left: 12px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 19px;
}

.tile {
  position: relative;
  border: 1px solid #dfe7f2;
  border-radius: 16px;
  box-shadow: 0 4px 15px #25396108;
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease;
}

.tile:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 24px rgb(15 23 42 / 0.09);
}

.document {
  width: 100%;
  padding: 13px;
  text-align: left;
}

.cover {
  display: block;
  position: relative;
  height: 137px;
  border-radius: 12px;
  overflow: hidden;
  background: #def4ed;
  color: #176858;
}

.tile:nth-child(6n + 2) .cover { background: #ffebda; color: #a44d2e; }
.tile:nth-child(6n + 3) .cover { background: #ede7ff; color: #624491; }
.tile:nth-child(6n + 4) .cover { background: #ffe6eb; color: #953756; }
.tile:nth-child(6n + 5) .cover { background: #e0f2fa; color: #1d6380; }
.tile:nth-child(6n) .cover { background: #fbefd0; color: #905526; }

.cover-title, .title {
  display: block;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.cover-title {
  position: absolute;
  left: 8%;
  top: 14%;
  max-width: 60%;
  font: 600 25px/1.4 "Songti SC", serif;
}

.badge {
  position: absolute;
  right: 10px;
  bottom: 10px;
  padding: 4px 9px;
  font-size: 12px;
  border-radius: 7px;
  background: #fffe;
  color: #213950;
}

.title {
  margin: 14px 34px 4px 5px;
  font-size: 18px;
}

.document .metadata {
  display: block;
  margin: 0 32px 3px 5px;
}

.delete {
  position: absolute;
  right: 12px;
  bottom: 18px;
  padding: 10px;
  color: #72829a;
}

.delete svg {
  display: block;
  width: 18px;
  height: 18px;
}

.hero .delete {
  top: 12px;
  bottom: auto;
  color: white;
  background: #13367266;
}

.delete:hover {
  color: #bd3445;
  background: #fff0f0;
}

dialog {
  margin: auto;
  width: min(400px, 92%);
  padding: 26px;
  border: none;
  border-radius: 18px;
  color: #152540;
  box-shadow: 0 20px 60px #14274733;
}

dialog::backdrop { background: #10213e70; }
dialog h2 { margin: 0 0 10px; font-size: 23px; }
#delete-description { color: #52637b; overflow-wrap: anywhere; margin-bottom: 24px; }
dialog .actions { justify-content: flex-end; }
dialog button { padding: 12px 20px; background: #eef2f8; }
dialog .confirm-delete { background: #d12d40; color: white; }
dialog button:enabled:hover { filter: brightness(.94); }
dialog button:disabled { opacity: .65; cursor: wait; }

.empty {
  padding: 50px 0;
  text-align: center;
  color: #63748f;
}

[role="alert"] {
  color: #b91c1c;
  margin-bottom: 16px;
}

@media (max-width: 850px) {
  .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .heading { align-items: stretch; flex-direction: column; }
  input { flex: 1; }
}

@media (max-width: 600px) {
  main { margin: 22px auto; }
  h1 { font-size: 27px; }
  input, .new, .open { padding: 11px 9px; font-size: 13px; }
  .hero { padding: 22px 17px; }
  .hero h2 { font-size: 27px; }
  .hero .delete { top: auto; bottom: 12px; }
  .metadata { font-size: 11px; }
  .grid { gap: 12px; }
  .document { padding: 8px; }
  .cover { height: 112px; }
  .cover-title { font-size: clamp(14px, 4.3vw, 19px); }
  .badge { font-size: 10px; right: 6px; bottom: 6px; }
  .title { font-size: 16px; margin: 10px 30px 2px 0; }
  .document .metadata { margin: 0; }
  .tile .delete { padding: 8px; right: 2px; bottom: 20px; }
}
</style>
