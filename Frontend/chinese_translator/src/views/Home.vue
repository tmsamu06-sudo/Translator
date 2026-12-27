<script setup>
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

const documents = computed(() => store.documents);

const previewText = (pages) => {
  const page = pages.find((item) => item?.length || item?.text?.trim());
  const text = Array.isArray(page)
    ? page.slice(0, 400).join(" ")
    : (page?.text ?? page ?? "");
  return text
    .replace(/\s+/gu, " ")
    .replace(
      /([\p{Script=Han}，。！？、；：、“‘（]) +(?=[\p{Script=Han}，。！？、；：”’）])/gu,
      "$1",
    )
    .trim();
};

const formatLastOpened = (value) => {
  if (!value) return "";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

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

const deleteDoc = async (document) => {
  try {
    await axios.delete(`http://127.0.0.1:8000/delete-document/${document.id}`, {
      params: { user_id: store.user.id },
    });
    store.documents = store.documents.filter((item) => item.id !== document.id);
  } catch (error) {
    console.error("Could not delete document:", error);
  }
};
</script>
<template>
  <div class="create">
    <h1 class="title">Create new study document</h1>
    <div class="createnew" @click="createNewDoc">
      <p>+</p>
    </div>
  </div>
  <div class="docs">
    <h1 class="title">Latest documents</h1>
    <p v-if="documentsLoadError" class="load-error">{{ documentsLoadError }}</p>
    <div class="document-div">
      <div
        class="doc"
        v-for="document in documents"
        :key="document.id"
        @click="openDocument(document.id)"
      >
        <div class="preview">
          <p class="excerpt" lang="zh">
            {{ previewText(document.extracted_text) }}
          </p>
          <span class="empty-preview">No text yet</span>
          <span v-if="document.images.length" class="page-count">
            {{ document.images.length }}
            {{ document.images.length === 1 ? "page" : "pages" }}
          </span>
        </div>
        <div class="bottom">
          <div class="text">
            <p class="doc-title">{{ document.title }}</p>
            <div class="last-opened">
              <span>Last Opened:</span>
              <time :datetime="document.last_opened">
                {{ formatLastOpened(document.last_opened) }}
              </time>
            </div>
          </div>
          <div class="opt" @click.stop="deleteDoc(document)">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M4 7h16" />
              <path d="M10 11v6M14 11v6" />
              <path d="m5 7 1 13h12l1-13" />
              <path d="M9 7V4h6v3" />
            </svg>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
<style scoped>
.create,
.docs {
  width: min(100% - 32px, 960px);
  margin-inline: auto;
  margin-top: 20px;
}

.title {
  font-weight: 500;
  font-size: 20px;
}

.createnew {
  width: 150px;
  height: 200px;
  border: 2px dashed #cbd5e1;
  margin-top: 20px;
  background: #fff;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease;
  display: flex;
  justify-content: center;
  align-items: center;
  cursor: pointer;
  border-radius: 5px;
}

.createnew:hover {
  border: 2px dashed oklch(62.248% 0.19971 255.484);
  background: #f8faff;
}

.createnew p {
  font-size: 100px;
  pointer-events: none;
  font-weight: 100;
  margin-top: -10px;
  color: rgba(114, 114, 114, 0.5);
}

.createnew:hover p {
  color: oklch(62.248% 0.19971 255.484);
}

.docs {
  margin-block: clamp(28px, 5vw, 60px) 32px;
}

.load-error {
  margin-top: 12px;
  color: #b91c1c;
  font-size: 14px;
}

.document-div {
  margin-top: 20px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 210px), 1fr));
  gap: 20px;
}

.doc {
  width: 100%;
  min-height: 340px;
  box-sizing: border-box;
  border: 1px solid #e2e8f0;
  background: #fff;
  cursor: pointer;
  border-radius: 12px;
  position: relative;
  overflow: hidden;
  box-shadow: 0 2px 8px rgb(15 23 42 / 0.04);
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease,
    border-color 0.18s ease;
}

.doc:hover {
  transform: translateY(-3px);
  border-color: #cbd5e1;
  box-shadow: 0 10px 24px rgb(15 23 42 / 0.09);
}

.text {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.doc-title {
  width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.preview {
  --lines: 8;
  display: flex;
  flex-direction: column;
  padding: 14px;
  margin: 12px 12px 0;
  height: 270px;
  border-radius: 8px;
  background: #f5f8fc;
  color: #26364e;
}

.excerpt {
  font-size: 16px;
  line-height: 1.65;
  line-break: strict;
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: var(--lines);
  overflow: hidden;
}

.empty-preview,
.page-count {
  color: #596d87;
  font-size: 13px;
}

.empty-preview {
  margin: auto;
}
.excerpt:not(:empty) + .empty-preview {
  display: none;
}
.page-count {
  margin-top: auto;
  padding-top: 8px;
}

.bottom {
  width: 90%;
  margin-left: 5%;
  margin-top: 5%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  position: relative;
}

.last-opened {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  margin-top: 5px;
  font-size: 11px;
  color: #64748b;
}

.last-opened time {
  color: #334155;
  padding-bottom: 10px;
}

.opt {
  height: 44px;
  width: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 50%;
  color: #dc2626;
  transition:
    background-color 0.18s ease,
    color 0.18s ease;
  margin-bottom: 10px;
}

.opt svg {
  display: block;
  stroke: currentColor;
}

.opt:hover {
  background: #fee2e2;
  color: #b91c1c;
}

@media (max-width: 600px) {
  .createnew {
    width: 100%;
    height: 92px;
  }
  .createnew p {
    font-size: 64px;
  }
  .document-div {
    gap: 12px;
  }
  .doc {
    min-height: 0;
  }
  .preview {
    --lines: 4;
    height: 162px;
  }
}
</style>
