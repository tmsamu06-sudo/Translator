<script setup>
import { ref, shallowRef, computed, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { stateStore } from "../store/store";
import axios from "axios";
import panda from "../assets/reader/panda.svg";
import pagoda from "../assets/reader/pagoda.svg";
import lanterns from "../assets/reader/lanterns.svg";
import koi from "../assets/reader/koi.svg";
import sails from "../assets/reader/sails.svg";

const store = stateStore();
const router = useRouter();
const route = useRoute();

const doc = computed(() => store.getDocumentById(Number(route.params.id)));
const activeIndex = ref(0);
const imageList = ref(null);
const illustrations = [panda, pagoda, lanterns, koi, sails];
const illustration = ref("");
const pageWords = computed(
  () => doc.value?.extracted_text[activeIndex.value] ?? [],
);

watch(
  () => route.params.id,
  () => {
    illustration.value =
      illustrations[Math.floor(Math.random() * illustrations.length)];
  },
  { immediate: true },
);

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
const selection = shallowRef(null);
let analysisRequestId = 0;
let analysisController = null;

const cancelAnalysis = () => {
  analysisRequestId++;
  analysisController?.abort();
  analysisController = null;
};

const parseAnalysis = (value) => {
  if (value && typeof value === "object" && !Array.isArray(value)) return value;
  if (typeof value !== "string") throw new Error("Invalid AI response");

  const cleaned = value
    .trim()
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();

  let parsed = cleaned;
  for (let attempt = 0; attempt < 3; attempt++) {
    if (typeof parsed !== "string") break;
    try {
      parsed = JSON.parse(parsed);
      continue;
    } catch {
      const start = parsed.indexOf("{");
      const end = parsed.lastIndexOf("}");
      if (start === -1 || end <= start) break;
      parsed = parsed.slice(start, end + 1);
    }
  }

  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed))
    throw new Error("Invalid AI response");
  return parsed;
};

watch(
  doc,
  async (document) => {
    if (document) {
      store.activeDocumentId = document.id;
      title.value = document.title;
      editMode.value = false;
      saveError.value = "";
      activeIndex.value = 0;
      cancelAnalysis();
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
    const images = [...document.images];
    const extractedText = [...document.extracted_text];
    let index = images.findIndex(
      (image) => image.id === data.image_id,
    );
    if (index === -1) {
      index = Number.isInteger(data.page) ? data.page : images.length;
      if (index < 0) index = 0;
      images.splice(index, 0, {
        id: data.image_id,
        url,
        text: (data.result ?? []).join(" "),
      });
    } else {
      images[index] = {
        ...images[index],
        text: (data.result ?? []).join(" "),
      };
    }
    extractedText[index] = data.result ?? [];

    store.updateDocument(document.id, {
      images,
      extracted_text: extractedText,
    });
    if (doc.value === document) addActive(index);
  } catch (error) {
    imageError.value = "Upload failed. Please try again.";
    console.error(error);
  } finally {
    const updatedDocument = store.getDocumentById(document.id);
    if (!updatedDocument?.images.some((image) => image.url === url))
      URL.revokeObjectURL(url);
    pendingPreview.value = "";
  }
};

const addActive = (index) => {
  if (editMode.value) return;
  cancelAnalysis();
  activeIndex.value = index;
  selection.value = null;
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
  const words = pageWords.value;
  const { word, context } = getContext(words, index);
  cancelAnalysis();
  const requestId = ++analysisRequestId;
  analysisController = new AbortController();
  const selected = { index, word, analysis: null, error: null, revision: 0 };
  selection.value = selected;

  try {
    const { data } = await axios.post(
      "http://127.0.0.1:8000/analyze-word",
      { word, context },
      {
        signal: analysisController.signal,
        timeout: 30_000,
      },
    );

    if (
      requestId !== analysisRequestId ||
      selection.value?.index !== index ||
      selection.value?.word !== word
    )
      return;

    const analysis = parseAnalysis(data);
    const normalizedAnalysis = {
      word: analysis.word ?? word,
      pinyin: analysis.pinyin ?? "",
      meaning: analysis.meaning ?? "",
      example: analysis.example ?? "",
      example_pinyin: analysis.example_pinyin ?? "",
      example_meaning: analysis.example_meaning ?? "",
    };
    if (
      !normalizedAnalysis.meaning &&
      !normalizedAnalysis.example &&
      !normalizedAnalysis.pinyin
    )
      throw new Error("Incomplete AI response");

    selection.value = {
      ...selection.value,
      analysis: normalizedAnalysis,
      error: null,
      revision: (selection.value.revision ?? 0) + 1,
    };
  } catch (error) {
    if (
      axios.isCancel(error) ||
      requestId !== analysisRequestId ||
      selection.value?.index !== index ||
      selection.value?.word !== word
    )
      return;

    const message =
      error.code === "ECONNABORTED" || error.code === "ERR_CANCELED"
        ? "The word analysis timed out. Please select the word again."
        : error.response?.status === 429
          ? "AI rate limit reached. Please try again later."
          : error.response?.data?.detail ||
            "Could not analyze this word. Select it again to retry.";
    selection.value = {
      ...selection.value,
      analysis: null,
      error: message,
      revision: (selection.value.revision ?? 0) + 1,
    };
  } finally {
    if (requestId === analysisRequestId) analysisController = null;
  }
};

const editText = () => {
  cancelAnalysis();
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
      const images = [...document.images];
      images[index] = { ...images[index], text: data.text };
      const extractedText = [...document.extracted_text];
      extractedText[index] = data.result;
      store.updateDocument(document.id, {
        images,
        extracted_text: extractedText,
      });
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

    const images = document.images.filter((_, imageIndex) => imageIndex !== index);
    const extractedText = document.extracted_text.filter(
      (_, textIndex) => textIndex !== index,
    );
    store.updateDocument(document.id, {
      images,
      extracted_text: extractedText,
    });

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
  <main v-if="doc" class="reader">
    <div class="study-heading">
      <div class="path"><RouterLink to="/">Documents</RouterLink> / Reader</div>
      <div class="top">
        <h1 v-if="!editMode" :title="title">{{ title }}</h1>
        <input
          v-else
          class="title-edit"
          v-model="title"
          :disabled="saving"
          aria-label="Document title"
          @keydown.enter.prevent="saveText()"
        />
        <button
          v-if="!editMode"
          class="textbtn editbutton"
          :disabled="!!pendingPreview || deleting"
          @click="editText"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 5l4 4M4 16 17 3a2.83 2.83 0 0 1 4 4L8 20l-5 1z" />
          </svg>
          Edit
        </button>
        <button
          v-else
          class="textbtn savebutton"
          :disabled="saving"
          @click="saveText()"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 12l5 5L20 6" />
          </svg>
          Save
        </button>
      </div>
    </div>

    <div class="content">
      <aside class="left panel" aria-label="Pages">
        <h2>Pages</h2>
        <div class="image-list" ref="imageList">
          <div
            v-for="(image, index) in doc.images"
            :key="image.id ?? image.url"
            class="image_preview"
            :class="{ active: index === activeIndex }"
          >
            <button
              class="thumbnail"
              :disabled="editMode"
              @click="addActive(index)"
              :aria-current="index === activeIndex ? 'page' : undefined"
            >
              <img
                :src="image.url"
                :alt="`Page ${index + 1}`"
                @error="imageError = `Page ${index + 1} image could not be loaded.`"
              />
              {{ index + 1 }}
            </button>
            <button
              class="delete"
              :disabled="!!pendingPreview || deleting || editMode"
              :aria-label="`Delete page ${index + 1}`"
              @click="removeImgWithText(index)"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M6 6l12 12M18 6 6 18" />
              </svg>
            </button>
          </div>
        </div>
        <p v-if="imageError" role="alert">{{ imageError }}</p>
        <label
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
          <img
            v-if="pendingPreview"
            class="pending"
            :src="pendingPreview"
            alt=""
          />
          <svg v-else viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6" />
          </svg>
          <span role="status">{{
            pendingPreview
              ? "Processing…"
              : dragging && !uploadDisabled
                ? "Drop image here"
                : "Add image"
          }}</span>
        </label>
      </aside>

      <article class="center panel">
        <div class="banner" :class="{ night: illustration === lanterns }">
          <img :src="illustration" alt="" />
          <div v-if="doc.images.length" class="page-label">
            Page <strong>{{ String(activeIndex + 1).padStart(2, "0") }}</strong>
          </div>
        </div>
        <p v-if="saveError" role="alert">{{ saveError }}</p>
        <div v-if="editMode && doc.images[editingPage]" class="edit">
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
        <div
          v-else-if="pageWords.length"
          class="pages"
          :key="activeIndex"
          lang="zh"
        >
          <button
            v-for="(word, i) in pageWords"
            :key="i"
            :disabled="!/[\p{L}\p{N}]/u.test(word)"
            @click="selectWord(i)"
            :class="{ selected: i === selection?.index }"
          >
            {{ word }}
          </button>
        </div>
        <p v-else class="empty">
          {{
            doc.images.length
              ? "No text on this page yet."
              : "Add an image to start reading."
          }}
        </p>
        <div v-if="doc.images.length && !editMode" class="pager">
          <button
            aria-label="Previous page"
            :disabled="activeIndex === 0"
            @click="addActive(activeIndex - 1)"
          >
            ←
          </button>
          <span aria-live="polite"
            >{{ activeIndex + 1 }} / {{ doc.images.length }}</span
          >
          <div class="track">
            <div
              :style="{
                width: ((activeIndex + 1) / doc.images.length) * 100 + '%',
              }"
            ></div>
          </div>
          <button
            aria-label="Next page"
            :disabled="activeIndex + 1 >= doc.images.length"
            @click="addActive(activeIndex + 1)"
          >
            →
          </button>
        </div>
      </article>

      <aside class="right panel">
        <div class="summary">
          <h2>Word details</h2>
          <button
            v-if="selection"
            aria-label="Close word details"
            @click="
              cancelAnalysis();
              selection = null;
            "
          >
            ×
          </button>
        </div>
        <div class="no-word empty" v-if="!selection">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 11v5m0-9v.5" />
          </svg>
          <span>Select a word to see details</span>
        </div>
        <div
          v-else
          :key="`${activeIndex}-${selection.index}-${selection.word}-${selection.revision ?? 0}`"
          class="details"
          aria-live="polite"
        >
          <div class="word">
            <h2 class="hanzi" lang="zh">{{ selection.word }}</h2>
            <p v-if="selection.analysis" class="pinyin">
              {{ selection.analysis.pinyin }}
            </p>
          </div>
          <p v-if="selection.error" role="alert">{{ selection.error }}</p>
          <p v-else-if="!selection.analysis" role="status">Analyzing…</p>
          <template v-else>
            <section>
              <h3>Meaning</h3>
              <p class="meaning" lang="hu">{{ selection.analysis.meaning }}</p>
            </section>
            <section class="example-box">
              <h3>Example sentence</h3>
              <p class="example" lang="zh">
                <template
                  v-for="(part, i) in (selection.analysis.example || '').split(
                    selection.word,
                  )"
                  :key="i"
                  ><mark v-if="i">{{ selection.word }}</mark
                  >{{ part }}</template
                >
              </p>
              <p class="pronunciation">
                {{ selection.analysis.example_pinyin }}
              </p>
              <p class="translation" lang="hu">
                {{ selection.analysis.example_meaning }}
              </p>
            </section>
          </template>
        </div>
        <div v-if="selection?.analysis" class="down">
          <button class="addToFlashcards" @click="addToFlashcards">
            <span aria-hidden="true">＋</span> Add to flashcards
          </button>
        </div>
      </aside>
    </div>
  </main>
  <p v-else class="empty" role="status">
    {{
      store.documentsLoaded
        ? "Document not found. Returning home…"
        : "Loading document…"
    }}
  </p>
</template>

<style scoped>
.reader {
  --blue: #245cff;
  --line: #dfe7f2;
  --muted: #60738e;
  --wash: #edf3ff;
  height: calc(100dvh - 60px);
  padding: 22px max(4%, (100% - 1360px) / 2);
  display: flex;
  flex-direction: column;
  gap: var(--group-gap);
  background: #f5f8fd;
  color: #162841;
  line-height: 1.45;
}

.top,
.textbtn,
.pager,
.summary,
.empty,
.image-upload,
.no-word {
  display: flex;
  align-items: center;
  gap: var(--item-gap);
}
.top,
.pager,
.summary {
  justify-content: space-between;
}
.top {
  margin-top: var(--item-gap);
}
.top h1,
.top .title-edit {
  margin-top: 0;
  min-width: 0;
}
.textbtn {
  flex-shrink: 0;
}
.path {
  word-spacing: 6px;
}
h1 {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
h2 {
  font-size: 17px;
}
button {
  border: none;
  cursor: pointer;
  color: inherit;
  background: transparent;
  font: inherit;
}
button:disabled {
  cursor: default;
}
button:focus-visible,
.image-upload:focus-within {
  outline: 2px solid var(--blue);
  outline-offset: 1px;
}
svg {
  width: 18px;
  height: 18px;
  stroke: currentColor;
  fill: none;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.textbtn,
.pager button,
.delete-text {
  background: white;
  border: 1px solid var(--line);
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  padding: 9px 14px;
}
.textbtn:enabled:hover,
.pager button:enabled:hover {
  background: var(--wash);
  color: var(--blue);
}
.textbtn:disabled,
.pager button:disabled,
.disabled {
  opacity: 0.5;
}
.textbtn.savebutton,
.down button {
  background: var(--blue);
  color: white;
}
.content {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: clamp(154px, 15%, 205px) minmax(0, 1fr) clamp(
      280px,
      27%,
      365px
    );
  grid-template-rows: minmax(0, 1fr);
  gap: var(--group-gap);
}
.panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  background: white;
  border: 1px solid var(--line);
  border-radius: 17px;
  box-shadow: 0 5px 18px #142d5108;
}
.left {
  padding: 14px;
  gap: 12px;
}
.image-list {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 3px;
  scrollbar-width: thin;
}
.image_preview {
  position: relative;
  border: 1px solid var(--line);
  border-radius: 10px;
  color: var(--muted);
  background: #f5f8fd;
}
.image_preview + .image_preview {
  margin-top: 12px;
}
.image_preview.active {
  background: var(--wash);
  color: var(--blue);
  border-color: var(--blue);
  box-shadow: 0 0 0 1px var(--blue);
}
.thumbnail {
  display: block;
  font-size: 13px;
  font-weight: 600;
  width: 100%;
  padding: 6px;
}
.thumbnail img {
  display: block;
  width: 100%;
  height: 105px;
  object-fit: contain;
  border-radius: 6px;
  background: white;
  margin-bottom: 4px;
}
.delete {
  position: absolute;
  top: 4px;
  right: 4px;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  background: #ffffffed;
  box-shadow: 0 1px 5px #15254022;
  border-radius: 50%;
}
.delete:enabled:hover {
  color: #bb2438;
  background: #fff0f1;
}
.image-upload {
  flex: none;
  flex-direction: column;
  justify-content: center;
  position: relative;
  border-radius: 10px;
  background: var(--wash);
  color: var(--blue);
  border: 1px dashed var(--blue);
  font-size: 13px;
  font-weight: 600;
  padding: 14px 4px;
  cursor: pointer;
  text-align: center;
}
.image-upload > * {
  pointer-events: none;
}
.image-upload.disabled {
  cursor: default;
}
.image-upload:not(.disabled):hover,
.image-upload.dragging {
  background: #dce9ff;
}
#file_upload {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}
.pending {
  width: 100%;
  height: 38px;
  object-fit: contain;
}
.banner {
  position: relative;
  flex: none;
  color: #183247;
  height: clamp(86px, 20%, 158px);
}
.banner.night {
  color: white;
}
.banner img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 40%;
}
.page-label {
  position: absolute;
  left: 5%;
  top: 50%;
  transform: translateY(-50%);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 1.8px;
  text-transform: uppercase;
}
.page-label strong {
  display: block;
  font-size: clamp(24px, 2.4vw, 50px);
}
.pages,
.edit,
.details {
  min-height: 0;
  flex: 1;
  overflow-y: auto;
  scrollbar-width: thin;
}
.pages {
  padding: 20px clamp(18px, 2.7vw, 44px);
  font:
    clamp(20px, 1.8vw, 24px)/2 "Songti SC",
    "Noto Serif CJK SC",
    serif;
}
.pages button {
  max-width: 100%;
  overflow-wrap: anywhere;
  font: inherit;
  font-family: inherit;
  line-height: 1.45;
  letter-spacing: 0.035em;
  border-radius: 5px;
}
.pages button:enabled:hover {
  background: var(--wash);
  color: var(--blue);
}
.pages button.selected {
  background: var(--blue);
  color: white;
}
.pager {
  flex: none;
  padding: 14px 22px;
  border-top: 1px solid var(--line);
  font-size: 14px;
  font-weight: 600;
}
.pager button {
  padding: 0;
  width: 40px;
  height: 40px;
  font-size: 20px;
}
.track {
  width: 38%;
  height: 5px;
  background: var(--wash);
  border-radius: 8px;
}
.track div {
  height: 100%;
  border-radius: inherit;
  background: var(--blue);
}
.empty {
  flex: 1;
  justify-content: center;
  color: #60738e;
  text-align: center;
  padding: 16px;
}
.edit {
  display: flex;
  flex-direction: column;
  padding: 16px;
  gap: 12px;
}
.title-edit,
.text-edit {
  border: 1px solid var(--line);
  padding: 10px;
  border-radius: 10px;
  font-size: 16px;
  width: 100%;
}
.title-edit {
  max-width: 550px;
}
.text-edit {
  flex: 1;
  resize: none;
  min-height: 110px;
  line-height: 1.7;
}
.title-edit:focus,
.text-edit:focus {
  outline: none;
  border-color: var(--blue);
}
.delete-text {
  align-self: start;
  color: #b91c1c;
  border-color: #fecaca;
}
.delete-text:hover {
  background: #fef2f2;
}
[role="alert"] {
  color: #b91c1c;
  padding: 8px;
  font-size: 14px;
}
.summary {
  background: #f0f5ff;
  color: #1a469b;
  padding: 13px var(--group-gap);
  min-height: 62px;
  flex: none;
}
.summary button {
  width: 34px;
  height: 34px;
  font-size: 20px;
  border-radius: 9px;
  background: transparent;
  color: inherit;
}
.no-word {
  flex-direction: column;
}
.no-word svg {
  width: 38px;
  height: 38px;
  color: #9faec2;
}
.summary button:hover {
  background: #dfeaff;
}
.details {
  display: grid;
  align-content: start;
  gap: var(--group-gap);
  text-align: left;
  padding: var(--group-gap);
  overflow-wrap: anywhere;
}
.hanzi {
  font-size: 46px;
  line-height: 1.25;
}
.pinyin,
.pronunciation {
  color: var(--blue);
  font-weight: 500;
}
.pinyin {
  font-size: 19px;
}
.details .word,
.details section {
  display: grid;
  gap: var(--item-gap);
}
.details .word {
  padding-bottom: var(--group-gap);
  border-bottom: 1px solid var(--line);
}
.details h3 {
  font-size: 11px;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #526989;
}
.meaning {
  font-size: 18px;
  font-weight: 600;
}
.details .example-box {
  background: #f4f7fe;
  border-radius: 12px;
  padding: 16px;
}
.example {
  font-size: 21px;
  line-height: 1.6;
}
.example mark {
  color: #174bcc;
  background: #dce8ff;
  border-radius: 4px;
}
.pronunciation {
  font-size: 14px;
  line-height: 1.6;
}
.translation {
  font-size: 15px;
  line-height: 1.55;
}
.down {
  padding: 14px var(--group-gap);
  border-top: 1px solid var(--line);
}
.down button {
  min-height: 40px;
  font-size: 14px;
  font-weight: 600;
  border-radius: 10px;
  width: 100%;
}
.down button:enabled:hover {
  background: #184ce0;
}

@media (max-width: 960px) {
  .content {
    grid-template-columns: minmax(0, 1fr) 280px;
    grid-template-rows: auto minmax(0, 1fr);
  }
  .left {
    grid-column: 1 / -1;
    flex-direction: row;
    align-items: center;
    padding: 8px;
    gap: 8px;
  }
  .left h2 {
    display: none;
  }
  .image-list {
    display: flex;
    gap: var(--item-gap);
    min-width: 0;
  }
  .image_preview {
    flex: 0 0 76px;
  }
  .image_preview + .image_preview {
    margin: 0;
  }
  .thumbnail {
    padding: 4px;
    font-size: 11px;
  }
  .thumbnail img {
    height: 48px;
    margin-bottom: 1px;
  }
  .image-upload {
    order: -1;
    min-width: 82px;
    height: 72px;
    gap: 4px;
    font-size: 12px;
  }
}
@media (max-width: 700px) {
  .reader {
    height: auto;
    min-height: calc(100dvh - 60px);
    padding: 18px 4%;
  }
  .content {
    display: flex;
    flex-direction: column;
  }
  .left {
    position: sticky;
    top: 60px;
    z-index: 2;
  }
  .pages {
    flex: none;
    max-height: 40dvh;
    padding: 14px;
    font-size: 20px;
  }
  .banner {
    height: clamp(72px, 18vw, 110px);
  }
  .page-label {
    font-size: 10px;
  }
  .pager {
    padding: 9px 14px;
  }
  .track {
    width: 24%;
  }
  .text-edit {
    min-height: 33dvh;
  }
  .right {
    min-height: 204px;
  }
  .summary {
    padding-block: 9px;
    min-height: 52px;
  }
  .details {
    flex: none;
  }
  .no-word {
    flex-direction: row;
    font-size: 14px;
  }
  .no-word svg {
    width: 26px;
  }
  .down {
    padding-block: 12px;
  }
}
@media (min-width: 701px) and (max-height: 650px) {
  .reader {
    min-height: 640px;
  }
  .banner {
    max-height: 126px;
  }
}
</style>
