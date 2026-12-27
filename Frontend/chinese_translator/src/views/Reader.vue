<script setup>
import { ref, computed, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { stateStore } from "../store/store";
import axios from "axios";

const store = stateStore();
const router = useRouter();
const route = useRoute();

const doc = computed(() => store.getDocumentById(Number(route.params.id)));
const activeIndex = ref(0);
const editableText = ref("");
const saving = ref(false);
const saveError = ref("");
const editingPage = ref(0);
let originalText = "";
const title = ref("");
const editMode = ref(false);
const activeBtnIndex = ref(null);
const previousActiveIndex = ref(0);

watch(
  doc,
  async (document) => {
    if (document) {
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

      store.activeDocumentId = document.id;
      title.value = document.title;
      editMode.value = false;
      saveError.value = "";
    } else if (store.documentsLoaded) {
      router.replace("/");
    }
  },
  { immediate: true },
);

const getPicture = (e) => {
  const uploaded_file = e.target.files[0];

  if (uploaded_file != null && doc.value) {
    const url = URL.createObjectURL(uploaded_file);
    const document = doc.value;
    const image = { id: null, url };
    const page = document.images.push(image) - 1;

    sendFile(uploaded_file, document, page);
  }

  e.target.value = "";
};

const sendFile = async (file, document, page) => {
  const formData = new FormData();

  formData.append("file", file);

  try {
    const response = await axios.post(
      `http://127.0.0.1:8000/file-upload/${document.id}`,
      formData,
      {
        params: { page },
        headers: {
          "Content-Type": "multipart/form-data",
        },
      },
    );

    document.images[page].id = response.data.image_id;
    document.extracted_text[page] = response.data.result;
  } catch (error) {
    console.log(error.message);
  }
};

const addActive = (index) => {
  activeIndex.value = index;
  activeBtnIndex.value = null;
};

const removeIndex = () => {
  if (activeIndex.value != 0 && doc.value.extracted_text.length > 0) {
    activeIndex.value -= 1;
    activeBtnIndex.value = null;
  }
};

const addIndex = () => {
  if (
    activeIndex.value != doc.value.extracted_text.length - 1 &&
    doc.value.extracted_text.length > 0
  ) {
    activeIndex.value += 1;
    activeBtnIndex.value = null;
  }
};

const setActiveBtn = (index) => {
  activeBtnIndex.value = index;
};

const editText = () => {
  editingPage.value = activeIndex.value;
  const page = doc.value.extracted_text[editingPage.value];
  originalText = Array.isArray(page) ? page.join(" ") : (page?.text ?? "");
  editableText.value = originalText;
  editMode.value = true;
};

const saveText = async () => {
  if (saving.value) return;
  const document = doc.value;
  const newTitle = title.value.trim();
  if (!newTitle) {
    saveError.value = "Title cannot be empty.";
    return;
  }

  saving.value = true;
  saveError.value = "";
  try {
    if (newTitle !== document.title) {
      const response = await axios.put(
        `http://127.0.0.1:8000/edit-title/${document.id}`,
        null,
        { params: { title: newTitle, user_id: store.user.id } },
      );
      document.title = response.data.title;
    }

    if (doc.value !== document) return;

    title.value = document.title;

    if (editableText.value && editableText.value !== originalText) {
      document.extracted_text[editingPage.value] =
        editableText.value.split(" ");
    }

    editMode.value = false;
  } catch {
    if (doc.value === document)
      saveError.value = "Could not save title. Try again.";
  } finally {
    saving.value = false;
  }
};

const addToFlashcards = () => {
  const wordObject = {
    word: doc.value.extracted_text[activeIndex.value][activeBtnIndex.value],
    meaning: "Meaning",
    known: null,
    example: "Example sentence",
  };
  doc.value.flashcard_words.push(wordObject);
};

const removeImgWithText = async (index) => {
  try {
    await axios.delete(
      `http://127.0.0.1:8000/delete-image/${doc.value.images[index].id}`,
    );
  } catch (error) {
    console.log(error.message);
  } finally {
    doc.value.images.splice(index, 1);
    doc.value.extracted_text.splice(index, 1);
  }
};
</script>
<template>
  <div v-if="doc" class="content">
    <div class="left">
      <p class="preview-text">Image Preview</p>
      <div
        v-for="(image, index) in doc.images"
        :key="image.id ?? image.url"
        class="image_preview"
        :class="{ active: index === activeIndex }"
        @click="addActive(index)"
      >
        <img :src="image.url" :alt="`Page ${index + 1}`" />
        <button class="delete" @click="removeImgWithText(index)">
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
      <label for="file_upload">
        <div class="image-upload">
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
          <span class="upload-text">Click to upload image</span>
        </div>
      </label>
      <input
        type="file"
        name=""
        id="file_upload"
        accept="image/*"
        @change="getPicture"
      />
    </div>
    <div class="center">
      <div class="arrows">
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
          @keydown.enter.prevent="saveText"
        />
        <button
          class="editbutton textbtn"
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
          @click="saveText"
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
      <p v-if="saveError" role="alert">{{ saveError }}</p>
      <div v-if="doc.extracted_text.length && editMode == false">
        <div
          class="extracted-text"
          v-for="(text, index) in doc.extracted_text"
          :key="index"
          :class="{ active_text: index === activeIndex }"
        >
          <button
            v-for="(word, i) in text"
            :key="i"
            @click="setActiveBtn(i)"
            :class="{ selected: i === activeBtnIndex }"
          >
            {{ word }}
          </button>
        </div>
      </div>
      <div class="edit" v-if="editMode == true">
        <textarea
          :disabled="saving"
          v-model="editableText"
          class="text-edit"
        ></textarea>
      </div>
    </div>
    <div class="right">
      <div class="right-content">
        <div class="no-word" v-if="activeBtnIndex == null">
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
        <div v-else>
          <div class="top-text">
            <h1 class="hanzi">
              {{ doc.extracted_text[activeIndex][activeBtnIndex] }}
            </h1>
          </div>
          <hr />
          <div class="meaning">
            <p>Meaning</p>
          </div>
          <hr />
          <div class="example-sentence">
            <p>Example sentence</p>
          </div>
          <div class="down">
            <button class="addToFlashcards" @click="addToFlashcards">
              Add To Flashcards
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
  grid-template-columns: 15% 66% 19%;
  height: calc(100vh - 60px);
}

.left {
  overflow: auto;
}

.preview-text {
  margin-left: 10%;
  font-size: 18px;
  font-weight: 500;
  margin-top: 20px;
}

.image-upload {
  border: 2px dashed rgba(110, 110, 110, 0.3);
  width: 80%;
  height: 160px;
  border-radius: 12px;
  transition: 0.15s ease;
  cursor: pointer;
  display: grid;
  place-items: center;
  padding: 5px;
  margin-left: 10%;
  margin-top: 20px;
}

.image-upload:hover {
  border-color: oklch(62.248% 0.19971 255.484);
}

svg {
  stroke: oklch(71.547% 0.00008 271.152);
  stroke-width: 2;
  width: 60px;
  margin-top: 15px;
}

.image-upload:hover svg {
  stroke: oklch(62.248% 0.19971 255.484);
}

.image-upload:hover .upload-text {
  color: oklch(62.248% 0.19971 255.484);
}

.upload-text {
  margin-top: -50px;
  font-size: 14px;
  color: oklch(71.547% 0.00008 271.152);
}

#file_upload {
  display: none;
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
  height: 100%;
  position: relative;
}

.center .top {
  display: flex;
  justify-content: space-between;
  margin-top: 60px;
  margin-inline: 150px;
}

.title {
  font-weight: 600;
  font-size: 28px;
  padding: 5px;
}

.title:focus {
  outline: 3px solid oklch(62.248% 0.19971 255.484);
  border-radius: 5px;
}

.textbtn {
  display: flex;
  align-items: center;
  width: 80px;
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
  width: 74%;
  margin-left: 13%;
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
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: absolute;
  top: 50%;
  pointer-events: none;
}

.arrows * {
  pointer-events: auto;
}

.arrow {
  width: 30px;
  cursor: pointer;
  margin: 0px 10px;
  transition: 0.2s ease;
}

.arrow:hover {
  stroke: black;
}

.left-btn {
  transform: rotate(180deg);
}

.text-edit {
  resize: none;
  width: 72%;
  margin-left: 13.5%;
  margin-top: 3%;
  height: 500px;
  padding: 20px;
  font-size: 16px;
  border-radius: 12px;
  border: 2px solid oklch(62.248% 0.19971 255.484);
  outline: none;
  line-height: 30px;
}

.title-edit {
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
  width: 80%;
  margin-left: 10%;
  height: 100%;
  position: relative;
  overflow: hidden;
}

.top-text {
  height: 100px;
  font-size: 20px;
}

.hanzi {
  margin-top: 15%;
}

.meaning,
.example-sentence {
  height: 70px;
  margin-top: 25px;
}

hr {
  width: 98%;
  margin-left: 1%;
  opacity: 0.3;
  border-radius: 20px;
}

.down button {
  background: oklch(54.6% 0.245 262.881);
  border: none;
  color: white;
  cursor: pointer;
  padding: 16px;
  width: 100%;
  font-size: 16px;
  font-weight: 600;
  transition: 0.2s ease;
  border-radius: 12px;
  position: absolute;
  top: 90%;
}

.down button:hover {
  background: oklch(48.678% 0.21299 262.695);
}
</style>
