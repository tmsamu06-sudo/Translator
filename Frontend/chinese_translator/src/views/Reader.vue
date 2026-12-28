<script setup>
import { ref, computed, watch, reactive } from "vue";
import { useRouter, useRoute } from "vue-router";
import { stateStore } from "../store/store";
import axios from "axios";

const store = stateStore();
const router = useRouter();
const route = useRoute();

const doc = computed(() => store.getDocumentById(Number(route.params.id)));
const activeIndex = ref(0);
const imageList = ref(null);

watch(
  activeIndex,
  () => {
    imageList.value?.querySelector(".active")?.scrollIntoView({
      block: "nearest",
      inline: "nearest",
    });
  },
  { flush: "post" },
);

const editableText = ref("");
const saving = ref(false);
const saveError = ref("");
const editingPage = ref(0);
let originalText = "";
const title = ref("");
const editMode = ref(false);
const selection = ref(null);

watch(
  doc,
  async (document) => {
    if (document) {
      store.activeDocumentId = document.id;
      title.value = document.title;
      editMode.value = false;
      saveError.value = "";
      activeIndex.value = 0;
      selection.value = null;
      try {
        const response = await axios.put(
          `http://127.0.0.1:8000/update-last-opened/${document.id}`,
          null,
          { params: { user_id: store.user.id } },
        );

        document.last_opened = response.data.last_opened;
      } catch (error) {
        console.error(error.message);
      }
    } else if (store.documentsLoaded) {
      router.replace("/");
    }
  },
  { immediate: true },
);

const pendingPreview = ref("");
const imageError = ref("");
const deleting = ref(false);

const dragging = ref(false);
const uploadDisabled = computed(
  () => !!pendingPreview.value || deleting.value || editMode.value,
);

const uploadImage = async (files) => {
  dragging.value = false;
  const document = doc.value;
  if (!document || uploadDisabled.value || !files.length) return;
  const file = files[0];
  if (files.length !== 1 || !file.type.startsWith("image/")) {
    imageError.value = "Choose one image file at a time.";
    return;
  }

  imageError.value = "";
  const url = URL.createObjectURL(file);
  pendingPreview.value = url;
  const formData = new FormData();
  formData.append("file", file);

  try {
    const { data } = await axios.post(
      `http://127.0.0.1:8000/file-upload/${document.id}`,
      formData,
      { params: { page: document.images.length } },
    );
    let index = document.images.findIndex(
      (image) => image.id === data.image_id,
    );
    if (index === -1) {
      index = document.images.push({ id: data.image_id, url }) - 1;
    }
    if (!document.extracted_text[index]?.length) {
      document.extracted_text[index] = data.result;
      document.images[index].text = data.result.join(" ");
    }
    if (doc.value === document) addActive(index);
  } catch (error) {
    imageError.value = "Upload failed. Please try again.";
    console.error(error);
  } finally {
    if (!document.images.some((image) => image.url === url))
      URL.revokeObjectURL(url);
    pendingPreview.value = "";
  }
};

const addActive = (index) => {
  if (editMode.value) return;
  activeIndex.value = index;
  selection.value = null;
};

const removeIndex = () => {
  if (activeIndex.value != 0 && doc.value.extracted_text.length > 0) {
    activeIndex.value -= 1;
    selection.value = null;
  }
};

const addIndex = () => {
  if (
    activeIndex.value != doc.value.extracted_text.length - 1 &&
    doc.value.extracted_text.length > 0
  ) {
    activeIndex.value += 1;
    selection.value = null;
  }
};

const endsSentence = (word) => /[。！？.!?]$/.test(word);

const getContext = (words, index) => {
  let start = index;
  let end = index;

  while (start > 0 && index - start < 30 && !endsSentence(words[start - 1]))
    start--;
  while (
    end < words.length - 1 &&
    end - index < 30 &&
    !endsSentence(words[end])
  )
    end++;

  const word = words[index].replace(/[。！？.!?]+$/, "");
  const sentence = words.slice(start, end + 1);

  sentence[index - start] = words[index].replace(word, `[${word}]`);
  return { word, context: sentence.join("") };
};

const selectWord = async (index) => {
  const words = doc.value.extracted_text[activeIndex.value];
  const { word, context } = getContext(words, index);
  const selected = reactive({ index, word });
  selection.value = selected;

  try {
    const { data } = await axios.post("http://127.0.0.1:8000/analyze-word", {
      word,
      context,
    });
    selected.analysis = typeof data === "string" ? JSON.parse(data) : data;
  } catch (error) {
    selected.error =
      error.response?.status === 429
        ? "AI rate limit reached. Please try again later."
        : "Could not analyze this word. Select it again to retry.";
  }
};

const editText = () => {
  editingPage.value = activeIndex.value;
  const page = doc.value.extracted_text[editingPage.value];
  originalText =
    doc.value.images[editingPage.value]?.text ?? page?.join(" ") ?? "";
  selection.value = null;
  editableText.value = originalText;
  editMode.value = true;
};

const saveText = async (remove = false) => {
  if (saving.value) return;
  const document = doc.value;
  const newTitle = title.value.trim();
  if (!remove && !newTitle) {
    saveError.value = "Title cannot be empty.";
    return;
  }

  const index = editingPage.value;
  const image = document.images[index];
  const text = remove ? "" : editableText.value;
  const changed = image && text !== originalText;
  if (
    changed &&
    !text.trim() &&
    !window.confirm("Delete this page’s text? The image will stay.")
  ) {
    return;
  }

  saving.value = true;
  saveError.value = "";
  try {
    if (!remove && newTitle !== document.title) {
      const response = await axios.put(
        `http://127.0.0.1:8000/edit-title/${document.id}`,
        null,
        { params: { title: newTitle, user_id: store.user.id } },
      );
      document.title = response.data.title;
    }

    if (changed) {
      const url = `http://127.0.0.1:8000/images/${image.id}/text`;
      const config = { params: { user_id: store.user.id } };
      const { data } = text.trim()
        ? await axios.put(url, { text }, config)
        : await axios.delete(url, config);
      image.text = data.text;
      document.extracted_text[index] = data.result;
    }

    if (doc.value !== document) return;
    if (remove && title.value !== document.title) {
      originalText = "";
      editableText.value = "";
      return;
    }
    title.value = document.title;
    editMode.value = false;
  } catch {
    if (doc.value === document)
      saveError.value = "Could not save changes. Try again.";
  } finally {
    saving.value = false;
  }
};

const addToFlashcards = async () => {
  const wordObject = {
    document_id: doc.value.id,
    ...selection.value.analysis,
    word: selection.value.word,
    known: null,
  };

  const response = await axios.post(
    "http://127.0.0.1:8000/create-flashcard",
    wordObject,
  );

  const document = store.getDocumentById(wordObject.document_id);
  document?.flashcard_words.unshift({ ...wordObject, id: response.data.id });
};

const removeImgWithText = async (index) => {
  const document = doc.value;
  const image = document.images[index];
  if (deleting.value || pendingPreview.value) return;

  deleting.value = true;
  imageError.value = "";

  try {
    await axios.delete(`http://127.0.0.1:8000/delete-image/${image.id}`);

    document.images.splice(index, 1);
    document.extracted_text.splice(index, 1);

    if (image.url.startsWith("blob:")) URL.revokeObjectURL(image.url);

    if (doc.value === document) {
      const next = activeIndex.value - Number(index < activeIndex.value);
      addActive(Math.max(0, Math.min(next, document.images.length - 1)));
    }
  } catch (error) {
    imageError.value = "Could not delete image. Please try again.";
    console.error(error);
  } finally {
    deleting.value = false;
  }
};
</script>
<template>
  <div v-if="doc" class="content">
    <div class="left">
      <p class="preview-text">Image Preview</p>
      <label for="file_upload">
        <div
          class="image-upload"
          :class="{
            dragging: dragging && !uploadDisabled,
            disabled: uploadDisabled,
          }"
          @dragover.prevent="dragging = true"
          @dragleave="dragging = false"
          @drop.prevent="uploadImage($event.dataTransfer.files)"
        >
          <input
            id="file_upload"
            type="file"
            accept="image/*"
            :disabled="uploadDisabled"
            @change="
              uploadImage($event.target.files);
              $event.target.value = '';
            "
          />
          <svg
            viewBox="-2.4 -2.4 28.80 28.80"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <g>
              <circle cx="10" cy="8.5" r="2" />

              <path
                d="M14.2647 15.9377L12.5473 14.2346C11.758 13.4519 11.3633 13.0605 10.9089 12.9137C10.5092 12.7845 10.079 12.7845 9.67922 12.9137C9.22485 13.0605 8.83017 13.4519 8.04082 14.2346L4.04193 18.2622M14.2647 15.9377L14.606 15.5991C15.412 14.7999 15.8149 14.4003 16.2773 14.2545C16.6839 14.1262 17.1208 14.1312 17.5244 14.2688C17.9832 14.4253 18.3769 14.834 19.1642 15.6515L20 16.5001M14.2647 15.9377L18.22 19.9628M18.22 19.9628C17.8703 20 17.4213 20 16.8 20H7.2C6.07989 20 5.51984 20 5.09202 19.782C4.7157 19.5903 4.40973 19.2843 4.21799 18.908C4.12583 18.7271 4.07264 18.5226 4.04193 18.2622M18.22 19.9628C18.5007 19.9329 18.7175 19.8791 18.908 19.782C19.2843 19.5903 19.5903 19.2843 19.782 18.908C20 18.4802 20 17.9201 20 16.8V13M11 4H7.2C6.07989 4 5.51984 4 5.09202 4.21799C4.7157 4.40973 4.40973 4.71569 4.21799 5.09202C4 5.51984 4 6.0799 4 7.2V16.8C4 17.4466 4 17.9066 4.04193 18.2622M18 9V6M18 6V3M18 6H21M18 6H15"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </g>
          </svg>
          <img
            v-if="pendingPreview"
            class="pending"
            :src="pendingPreview"
            alt=""
          />
          <span class="upload-text" role="status">{{
            pendingPreview
              ? "Processing…"
              : dragging && !uploadDisabled
                ? "Drop image here"
                : "Click or drop an image"
          }}</span>
        </div>
      </label>
      <div class="image-list" ref="imageList">
        <div
          v-for="(image, index) in doc.images"
          :key="image.id ?? image.url"
          class="image_preview"
          :class="{ active: index === activeIndex }"
          @click="addActive(index)"
        >
          <img :src="image.url" :alt="`Page ${index + 1}`" />
          <button
            class="delete"
            :disabled="!!pendingPreview || deleting || editMode"
            aria-label="Delete image"
            @click.stop="removeImgWithText(index)"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M6 6 L18 18" />
              <path d="M18 6 L6 18" />
            </svg>
          </button>
        </div>
      </div>
    </div>
    <div class="center">
      <div v-if="!editMode" class="arrows">
        <svg
          class="left-btn arrow"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          data-fg-d3bl37="0.8:22.1731:/src/app/App.tsx:164:15:6505:217:e:svg:e"
          data-fgid-d3bl37=":r1d:"
          @click="removeIndex"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M9 5l7 7-7 7"
            data-fg-d3bl38="0.8:22.1731:/src/app/App.tsx:165:17:6615:86:e:path"
          ></path>
        </svg>
        <svg
          class="arrow"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          data-fg-d3bl37="0.8:22.1731:/src/app/App.tsx:164:15:6505:217:e:svg:e"
          data-fgid-d3bl37=":r1d:"
          @click="addIndex"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M9 5l7 7-7 7"
            data-fg-d3bl38="0.8:22.1731:/src/app/App.tsx:165:17:6615:86:e:path"
          ></path>
        </svg>
      </div>
      <div class="top">
        <h3 class="title" v-if="editMode == false">
          {{ title }}
        </h3>
        <input
          v-else
          class="title-edit"
          v-model="title"
          :disabled="saving"
          aria-label="Document title"
          @keydown.enter.prevent="saveText()"
        />
        <button
          class="editbutton textbtn"
          :disabled="!!pendingPreview || deleting"
          @click="editText"
          v-if="editMode == false"
        >
          <svg
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            data-fg-d3bl56="0.8:22.1731:/src/app/App.tsx:209:15:8616:490:e:svg:x"
            data-fgid-d3bl56=":r1p:"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
              data-fg-d3bl59="0.8:22.1731:/src/app/App.tsx:213:19:8874:192:e:path"
            ></path>
          </svg>
          Edit
        </button>
        <button
          v-else
          class="savebutton textbtn"
          :disabled="saving"
          @click="saveText()"
        >
          <svg
            class="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M5 13l4 4L19 7"
            ></path>
          </svg>
          Save
        </button>
      </div>
      <p v-if="imageError" role="alert">{{ imageError }}</p>
      <p v-if="saveError" role="alert">{{ saveError }}</p>
      <div class="pages" v-if="doc.extracted_text.length && !editMode">
        <div
          class="extracted-text"
          v-for="(text, index) in doc.extracted_text"
          :key="index"
          :class="{ active_text: index === activeIndex }"
        >
          <button
            v-for="(word, i) in text"
            :key="i"
            :disabled="!/[\p{L}\p{N}]/u.test(word)"
            @click="selectWord(i)"
            :class="{ selected: i === selection?.index }"
          >
            {{ word }}
          </button>
        </div>
      </div>
      <div class="edit" v-if="editMode && doc.images[editingPage]">
        <textarea
          :disabled="saving"
          aria-label="Page text"
          v-model="editableText"
          class="text-edit"
        ></textarea>
        <button
          v-if="originalText"
          class="delete-text"
          :disabled="saving"
          @click="saveText(true)"
        >
          Delete text
        </button>
      </div>
    </div>
    <div class="right">
      <div class="right-content">
        <div class="no-word" v-if="!selection">
          <svg
            class="w-16 h-16 mx-auto mb-4 opacity-30"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            data-fg-d3bl101="0.8:22.1731:/src/app/App.tsx:299:15:13221:274:e:svg:e"
            data-fgid-d3bl101=":rat:"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              data-fg-d3bl102="0.8:22.1731:/src/app/App.tsx:300:17:13343:131:e:path"
            ></path>
          </svg>
          <span>Select a word to see details</span>
        </div>
        <div v-else class="details" aria-live="polite">
          <h2 class="hanzi" lang="zh">{{ selection.word }}</h2>
          <p v-if="selection.error" role="alert">{{ selection.error }}</p>
          <p v-else-if="!selection.analysis" role="status">Analyzing…</p>
          <template v-else>
            <p class="pinyin">{{ selection.analysis.pinyin }}</p>
            <section>
              <h3>Meaning</h3>
              <p class="meaning" lang="hu">{{ selection.analysis.meaning }}</p>
            </section>
            <section>
              <h3>Example sentence</h3>
              <p class="example" lang="zh">{{ selection.analysis.example }}</p>
              <p class="pronunciation">
                {{ selection.analysis.example_pinyin }}
              </p>
              <p class="translation" lang="hu">
                {{ selection.analysis.example_meaning }}
              </p>
            </section>
          </template>
          <div class="down">
            <button
              class="addToFlashcards"
              :disabled="!selection.analysis"
              @click="addToFlashcards"
            >
              <span aria-hidden="true">＋</span> Add to flashcards
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div v-else class="content loading-state">
    {{
      store.documentsLoaded
        ? "Document not found. Returning home…"
        : "Loading document…"
    }}
  </div>
</template>
<style scoped>
.loading-state {
  justify-content: center;
  align-items: center;
  color: #64748b;
}
.content {
  display: grid;
  grid-template-columns: clamp(190px, 15%, 300px) minmax(0, 1fr) clamp(
      272px,
      23%,
      360px
    );
  grid-template-rows: minmax(0, 1fr);
  height: calc(100vh - 60px);
  height: calc(100dvh - 60px);
}

.left {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
}

.left label {
  order: 1;
  flex-shrink: 0;
  padding-bottom: 16px;
  border-top: 1px solid #e2e8f0;
}

.image-list {
  flex: 1;
  overflow: auto;
  overscroll-behavior: contain;
  scroll-padding: 16px;
  padding-bottom: 12px;
}

.preview-text {
  margin-left: 10%;
  font-size: 18px;
  font-weight: 500;
  margin-top: 20px;
}

.image-upload {
  position: relative;
  border: 2px dashed rgba(110, 110, 110, 0.3);
  width: 80%;
  height: 160px;
  border-radius: 12px;
  transition: border-color 0.15s ease;
  cursor: pointer;
  display: grid;
  place-items: center;
  padding: 5px;
  margin-left: 10%;
  margin-top: 20px;
}

.image-upload:has(.pending) svg {
  visibility: hidden;
}
.pending {
  position: absolute;
  inset: 4%;
  width: 92%;
  height: 66%;
  object-fit: contain;
}
.delete:disabled {
  opacity: 0.5;
  cursor: default;
}

.image-upload > * {
  pointer-events: none;
}

.image-upload.disabled {
  cursor: not-allowed;
}

.image-upload:focus-within,
.image-upload.dragging {
  background: #eff6ff;
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.image-upload:not(.disabled):hover,
.image-upload.dragging {
  border-color: oklch(62.248% 0.19971 255.484);
}

svg {
  stroke: oklch(71.547% 0.00008 271.152);
  stroke-width: 2;
  width: 60px;
  margin-top: 15px;
}

.image-upload:not(.disabled):hover svg,
.image-upload.dragging svg {
  stroke: oklch(62.248% 0.19971 255.484);
}

.image-upload:not(.disabled):hover .upload-text,
.image-upload.dragging .upload-text {
  color: oklch(62.248% 0.19971 255.484);
}

.upload-text {
  text-align: center;
  font-size: 14px;
  color: #52647c;
}

#file_upload {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}

.image_preview {
  width: 80%;
  height: 160px;
  border-radius: 12px;
  cursor: pointer;
  padding: 5px;
  margin-left: 10%;
  margin-top: 20px;
  position: relative;
}

.image_preview img {
  width: 100%;
  height: 100%;
  pointer-events: none;
  object-fit: contain;
}

.delete {
  position: absolute;
  top: -15px;
  right: -15px;
  border-radius: 50%;
  border: none;
  outline: none;
  width: 40px;
  height: 40px;
  cursor: pointer;
  display: flex;

  background: oklch(62.248% 0.19971 255.484);
}

.delete svg {
  stroke: white;
  margin-top: 22%;
}

.active {
  border: 3px solid oklch(62.248% 0.19971 255.484);
}

.center {
  border-left: 1px solid rgba(110, 110, 110, 0.3);
  border-right: 1px solid rgba(110, 110, 110, 0.3);
  overflow: auto;
  --gutter: clamp(52px, 6vw, 150px);
  padding: clamp(20px, 5vh, 60px) var(--gutter);
  position: relative;
}

.center .top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.title {
  font-weight: 600;
  font-size: clamp(20px, 3vw, 28px);
  overflow-wrap: anywhere;
  min-width: 0;
  padding: 5px;
}

.title:focus {
  outline: 3px solid oklch(62.248% 0.19971 255.484);
  border-radius: 5px;
}

.textbtn {
  display: flex;
  align-items: center;
  flex: 0 0 80px;
  min-height: 44px;
  justify-content: space-evenly;
  cursor: pointer;
  border: none;
  border-radius: 8px;
  padding: 10px;
  background: none;
  transition: 0.2s ease;
}

.textbtn:hover {
  background: oklch(94.27% 0.0059 264.659);
}

.textbtn svg {
  width: 17px;
  stroke: black;
  margin-top: 0px;
}

.savebutton {
  background: oklch(55.47% 0.2388 262.216);
  color: white;
}

.savebutton svg {
  stroke: white;
}

.savebutton:hover {
  background: oklch(48.678% 0.21299 262.695);
}

.extracted-text {
  margin-top: 3%;
  display: none;
}

.extracted-text.active_text {
  display: block;
}

.extracted-text button {
  padding: 5px;
  text-align: center;
  margin-left: 5px;
  margin-top: 5px;
  font-size: 16px;
  cursor: pointer;
  background-color: oklch(94.27% 0.0059 264.659);
  border: none;
  border-radius: 5px;
  transition: 0.2s ease;
}

.extracted-text button:hover {
  background-color: oklch(93.2% 0.032 255.585);
}

.extracted-text button.selected {
  background-color: oklch(88.2% 0.059 254.128);
}

.arrows {
  position: sticky;
  top: 50%;
  z-index: 1;
  height: 0;
  margin-inline: calc(-1 * var(--gutter));
  display: flex;
  justify-content: space-between;
  align-items: center;
  pointer-events: none;
}

.arrow {
  pointer-events: auto;
  width: 44px;
  height: 44px;
  padding: 8px;
  cursor: pointer;
  margin: 0;
  transition: 0.2s ease;
}

.arrow:hover {
  stroke: black;
}

.left-btn {
  transform: rotate(180deg);
}

.delete-text {
  display: block;
  margin: 8px 0;
  padding: 10px 14px;
  color: #b91c1c;
  background: #fff;
  border: 1px solid #fecaca;
  border-radius: 8px;
  cursor: pointer;
  font-size: 15px;
}

.delete-text:hover {
  background: #fef2f2;
}

.text-edit {
  resize: none;
  width: 100%;
  margin-top: 3%;
  height: clamp(180px, 50dvh, 500px);
  padding: 20px;
  font-size: 16px;
  border-radius: 12px;
  border: 2px solid oklch(62.248% 0.19971 255.484);
  outline: none;
  line-height: 30px;
}

.title-edit {
  flex: 1;
  min-width: 0;
  font-size: 16px;
  resize: none;
  border: 2px solid oklch(62.248% 0.19971 255.484);
  outline: none;
  border-radius: 8px;
  height: 40px;
  padding: 10px;
  box-sizing: border-box;
}

.no-word {
  display: flex;
  flex-direction: column;
  height: 100%;
  justify-content: center;
  align-items: center;
}

.no-word svg {
  stroke: oklch(71.547% 0.00008 271.152);
}

.no-word span {
  margin-top: 20px;
  color: oklch(71.547% 0.00008 271.152);
}

.right-content {
  min-height: 100%;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  overflow-wrap: anywhere;
  padding: clamp(24px, 5vh, 48px) clamp(18px, 2vw, 30px) 20px;
  color: #172338;
}

.hanzi {
  font-size: clamp(36px, 3.5vw, 48px);
  font-weight: 600;
  line-height: 1.25;
  margin-bottom: 6px;
}

.pinyin {
  color: #1d5ed7;
  font-size: 20px;
  font-weight: 500;
}

.details section {
  margin-top: 22px;
  padding-top: 20px;
  border-top: 1px solid #e2e8f0;
}

.details h3 {
  color: #596a81;
  font-size: 12px;
  font-weight: 650;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 10px;
}

.meaning {
  font-size: 19px;
  line-height: 1.45;
  font-weight: 500;
}

.example {
  font-size: 21px;
  line-height: 1.6;
  line-break: strict;
}

.pronunciation {
  margin-top: 5px;
  color: #52647c;
  font-size: 15px;
  line-height: 1.55;
}

.translation {
  margin-top: 14px;
  padding: 10px 12px;
  border-left: 3px solid #93b8fc;
  background: #f3f7ff;
  line-height: 1.5;
}

.extracted-text button:disabled {
  background: transparent;
  color: inherit;
  cursor: default;
}

.down button:disabled {
  opacity: 0.55;
  cursor: default;
}

.down button {
  background: oklch(54.6% 0.245 262.881);
  border: none;
  color: white;
  cursor: pointer;
  padding: 14px 8px;
  width: 100%;
  font-size: 15px;
  font-weight: 600;
  transition: 0.2s ease;
  border-radius: 12px;
}

.down button:enabled:hover {
  background: oklch(48.678% 0.21299 262.695);
}

.content.loading-state {
  display: flex;
}

.right {
  overflow: auto;
}
.details {
  display: flex;
  flex-direction: column;
}
.down {
  padding-top: 24px;
  margin-top: auto;
}
.no-word {
  text-align: center;
}
.extracted-text button {
  max-width: calc(100% - 5px);
  overflow-wrap: anywhere;
}

@media (max-width: 960px) {
  .content {
    grid-template-columns: minmax(0, 1fr) 256px;
    grid-template-rows: minmax(0, 1fr) auto;
  }

  .left {
    grid-column: 1 / -1;
    grid-row: 2;
    flex-direction: row;
    align-items: center;
    padding-left: 16px;
    min-height: 126px;
    background: white;
    border-top: 1px solid #ddd;
  }

  .preview-text {
    display: none;
  }
  .left label,
  .image_preview {
    flex: 0 0 min(128px, 36vw);
  }
  .left label {
    order: 0;
    padding: 0;
    border: none;
  }
  .image-list {
    display: flex;
    gap: 20px;
    padding: 18px 20px 12px;
  }
  .image-upload,
  .image_preview {
    width: 100%;
    height: 96px;
    margin: 0;
  }
  .image-upload svg {
    width: 36px;
    margin: 0;
  }
  .delete {
    right: -10px;
    top: -12px;
  }
  .center {
    border-left: none;
  }
  .extracted-text button {
    min-height: 40px;
    min-width: 40px;
  }
}

@media (max-width: 700px), (max-height: 520px) and (max-width: 960px) {
  .content {
    display: flex;
    flex-direction: column;
    height: auto;
    min-height: calc(100dvh - 60px);
  }

  .left {
    position: sticky;
    top: 60px;
    border-top: none;
    border-bottom: 1px solid #ddd;
    z-index: 2;
  }

  .center {
    padding: 16px;
    border-right: none;
    border-bottom: 1px solid #ddd;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
  }

  .center .top {
    grid-row: 1;
  }
  .center .pages,
  .arrows {
    grid-area: 4 / 1;
  }

  .arrows {
    position: static;
    align-self: center;
    margin-inline: -16px;
  }

  .pages {
    margin-inline: 28px;
    min-height: 48px;
  }

  .extracted-text {
    max-height: 40dvh;
    overflow-y: auto;
  }

  .right {
    flex: 1;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
  }
  .right-content {
    padding: 18px 16px;
  }
  .details section {
    margin-top: 16px;
    padding-top: 14px;
  }
  .no-word {
    flex-direction: row;
    gap: 8px;
  }
  .no-word svg {
    margin: 0;
    width: 28px;
  }
  .no-word span {
    margin: 0;
  }
}
</style>
