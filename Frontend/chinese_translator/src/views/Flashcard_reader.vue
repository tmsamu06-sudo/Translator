<script setup>
import { ref, onMounted, onUnmounted, computed, watch } from "vue";
import { stateStore } from "../store/store";
import { useRoute } from "vue-router";
import axios from "axios";

const store = stateStore();
const route = useRoute();

const doc = computed(() => store.getDocumentById(Number(route.params.id)));

watch(
  () => (doc.value?.flashcard_words?.length ? doc.value.id : null),
  async (documentId) => {
    if (documentId == null) return;
    try {
      const { data } = await axios.put(
        `http://127.0.0.1:8000/update-flashcards-last-opened/${documentId}`,
        null,
        { params: { user_id: store.user.id } },
      );
      const document = store.getDocumentById(documentId);
      if (document)
        document.flashcards_last_opened = data.flashcards_last_opened;
    } catch (error) {
      console.error("Could not save flashcard opening time:", error);
    }
  },
  { immediate: true },
);

const filteredList = ref([]);
const currentWordIndex = ref(0);
const activeBtnIndex = ref(0);
const options = ref(["All", "Still learning", "Known"]);
const flipped = ref(false);
const turning = ref(false);

function trackTurn(event) {
  if (event.propertyName === "transform") {
    turning.value = event.type === "transitionrun";
  }
}

const currentCard = computed(() => {
  if (!doc.value || !doc.value.flashcard_words) return null;

  let list;
  if (activeBtnIndex.value === 0) {
    list = doc.value.flashcard_words;
  } else {
    list = filteredList.value;
  }

  if (list && list[currentWordIndex.value]) {
    return list[currentWordIndex.value];
  }
  return null;
});

watch(currentCard, () => {
  turning.value = false;
});

watch(
  doc,
  (newDoc) => {
    if (newDoc && newDoc.flashcard_words) {
      filteredList.value = [...newDoc.flashcard_words];
      currentWordIndex.value = 0;
      activeBtnIndex.value = 0;
      flipped.value = false;
    }
  },
  { immediate: true },
);

const setActiveBtnIndex = (index) => {
  if (!doc.value || !doc.value.flashcard_words) return;

  activeBtnIndex.value = index;
  if (index == 1) {
    filteredList.value = doc.value.flashcard_words.filter(
      (word) => word.known == false,
    );
  } else if (index == 2) {
    filteredList.value = doc.value.flashcard_words.filter(
      (word) => word.known == true,
    );
  } else {
    filteredList.value = [...doc.value.flashcard_words];
  }
  currentWordIndex.value = 0;
  flipped.value = false;
};

const getCurrentList = () => {
  if (!doc.value || !doc.value.flashcard_words) return [];
  return activeBtnIndex.value == 0
    ? doc.value.flashcard_words
    : filteredList.value;
};

const changeIndex = (dir) => {
  const currentList = getCurrentList();
  if (currentList.length === 0) return;

  if (dir == "pos") {
    if (currentWordIndex.value < currentList.length - 1) {
      currentWordIndex.value++;
    }
  } else {
    if (currentWordIndex.value > 0) {
      currentWordIndex.value--;
    }
  }

  flipped.value = false;
};

const handleKeydown = (e) => {
  if (!currentCard.value || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === " " && e.target.closest("button, a")) return;
  if (
    e.key === "ArrowLeft" ||
    e.key === "ArrowRight" ||
    e.key === "ArrowUp" ||
    e.key === "ArrowDown" ||
    e.key === " "
  ) {
    e.preventDefault();
  }

  if (e.key == "ArrowLeft") {
    changeIndex("neg");
  } else if (e.key == "ArrowRight") {
    changeIndex("pos");
  } else if (e.key == "ArrowUp") {
    flipped.value = false;
  } else if (e.key == "ArrowDown") {
    flipped.value = true;
  } else if (e.key == " ") {
    flipped.value = !flipped.value;
  }
};

const cards = computed(() => doc.value?.flashcard_words ?? []);
const counts = computed(() => [
  cards.value.length,
  cards.value.filter((card) => card.known === false).length,
  cards.value.filter((card) => card.known === true).length,
]);
const total = computed(() => getCurrentList().length);

const stillLearning = async () => {
  if (!currentCard.value) return;

  await axios.put(
    `http://127.0.0.1:8000/edit-flashcard/${currentCard.value.id}`,
    false,
    {
      headers: { "Content-Type": "application/json" },
    },
  );

  currentCard.value.known = false;

  if (activeBtnIndex.value !== 0) {
    setActiveBtnIndex(activeBtnIndex.value);
  } else {
    changeIndex("pos");
  }
};

const setKnown = async () => {
  if (!currentCard.value) return;

  await axios.put(
    `http://127.0.0.1:8000/edit-flashcard/${currentCard.value.id}`,
    true,
    {
      headers: { "Content-Type": "application/json" },
    },
  );

  currentCard.value.known = true;

  if (activeBtnIndex.value !== 0) {
    setActiveBtnIndex(activeBtnIndex.value);
  } else {
    changeIndex("pos");
  }
};

const shuffle = () => {
  const currentList = getCurrentList();
  if (currentList.length < 2) return;

  const shuffled = [...currentList];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }

  if (shuffled[0] === currentCard.value) {
    [shuffled[0], shuffled[1]] = [shuffled[1], shuffled[0]];
  }

  if (activeBtnIndex.value === 0) {
    doc.value.flashcard_words = shuffled;
    filteredList.value = [...shuffled];
  } else {
    filteredList.value = shuffled;
  }

  currentWordIndex.value = 0;
  flipped.value = false;
};

const deleteFlashcard = async () => {
  try {
    await axios.delete(
      `http://127.0.0.1:8000/delete-flashcard/${currentCard.value.id}`,
    );

    let doc_index = store.documents.indexOf(doc.value);
    store.documents[doc_index].flashcard_words = store.documents[
      doc_index
    ].flashcard_words.filter((item) => item.id !== currentCard.value.id);
  } catch (error) {
    console.error("Could not delete flashcard:", error);
  }
};

onMounted(() => window.addEventListener("keydown", handleKeydown));
onUnmounted(() => window.removeEventListener("keydown", handleKeydown));
</script>

<template>
  <main class="practice">
    <p v-if="!store.documentsLoaded" class="empty" role="status">
      Loading flashcards…
    </p>
    <p v-else-if="store.documentsLoadFailed" class="empty" role="alert">
      Could not load flashcards.
    </p>
    <template v-else>
      <div class="heading">
        <div class="title">
          <div class="path">
            <RouterLink to="/flashcards">Vocabulary</RouterLink>
            <span v-if="doc" aria-hidden="true">/</span>
            <span :title="doc?.title">{{ doc?.title }}</span>
          </div>
          <h1>Flashcards</h1>
        </div>
        <div
          v-if="cards.length"
          class="filters"
          role="group"
          aria-label="Filter cards"
        >
          <button
            v-for="(option, index) in options"
            :key="option"
            :aria-pressed="activeBtnIndex === index"
            @click="setActiveBtnIndex(index)"
          >
            {{ option }} <span>{{ counts[index] }}</span>
          </button>
        </div>
      </div>

      <section v-if="currentCard" class="stage" aria-label="Study cards">
        <div class="counter">
          <span aria-live="polite"
            >{{ currentWordIndex + 1 }} / {{ total }}</span
          >
          <div class="track">
            <div
              :style="{ width: ((currentWordIndex + 1) / total) * 100 + '%' }"
            ></div>
          </div>
        </div>

        <div class="scene" :class="{ turning }">
          <button
            :key="currentCard.id"
            class="card"
            :class="{ flipped }"
            @transitionrun.self="trackTurn"
            @transitionend.self="trackTurn"
            @transitioncancel.self="trackTurn"
            :aria-pressed="flipped"
            @click="flipped = !flipped"
          >
            <span class="front face" :aria-hidden="flipped">
              <strong
                lang="zh"
                :class="{ long: currentCard.word.length > 5 }"
                >{{ currentCard.word }}</strong
              >
            </span>
            <span class="back face" :aria-hidden="!flipped">
              <span class="answer">
                <strong class="pinyin">{{ currentCard.pinyin }}</strong>
                <span class="meaning">{{ currentCard.meaning }}</span>
                <span v-if="currentCard.example" class="example" lang="zh">{{
                  currentCard.example
                }}</span>
                <span class="pronunciation">{{
                  currentCard.example_pinyin
                }}</span>
                <span class="translation">{{
                  currentCard.example_meaning
                }}</span>
              </span>
            </span>
          </button>
          <span class="status">
            {{
              currentCard.known == null
                ? "New"
                : currentCard.known
                  ? "Known"
                  : "Still learning"
            }}
          </span>
          <button
            type="button"
            class="delete"
            aria-label="Delete flashcard"
            @click="deleteFlashcard"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6m4-6v6" />
            </svg>
            Delete
          </button>
        </div>

        <div class="ratings">
          <button class="learn" @click="stillLearning">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 10a8 8 0 1 1 1 7M4 4v6h6" />
            </svg>
            Still learning
          </button>
          <button class="know" @click="setKnown">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 12l5 5L20 6" />
            </svg>
            Know
          </button>
        </div>
        <div class="navigation">
          <button @click="changeIndex('neg')" :disabled="!currentWordIndex">
            ← Previous
          </button>
          <button class="shuffle" @click="shuffle" :disabled="total < 2">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M3 6h3c5 0 7 12 12 12h3m-3-3 3 3-3 3M3 18h3q2 0 4-3m4-6q2-3 4-3h3m-3-3 3 3-3 3"
              />
            </svg>
            Shuffle
          </button>
          <button
            @click="changeIndex('pos')"
            :disabled="currentWordIndex + 1 >= total"
          >
            Next →
          </button>
        </div>
      </section>
      <p v-else class="empty" role="status">
        {{
          cards.length ? "No cards in this filter." : "No flashcards available"
        }}
      </p>
    </template>
  </main>
</template>

<style scoped>
.practice {
  width: min(960px, 92%);
  margin: 30px auto;
  color: #152540;
}

.heading,
.path,
.filters,
.counter,
.ratings,
.navigation,
button {
  display: flex;
  align-items: center;
  gap: 12px;
}

.heading {
  justify-content: space-between;
}
.title {
  min-width: 0;
}
.path,
.empty {
  color: #60738f;
  font-size: 13px;
}
.path a {
  color: inherit;
  text-decoration: none;
}
.path a:hover {
  text-decoration: underline;
}
.path span:last-child {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
h1 {
  margin-top: 4px;
  font-size: 27px;
  letter-spacing: -1px;
}
.empty {
  padding: 64px 0;
  text-align: center;
  font-size: 16px;
}

button {
  justify-content: center;
  border: 0;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
  font-weight: 600;
  border-radius: 12px;
}

button:focus-visible {
  outline: 3px solid #81aeff;
  outline-offset: 3px;
}
button:disabled {
  opacity: 0.45;
  cursor: default;
}
svg {
  width: 17px;
  height: 17px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.filters {
  background: #eaf0fa;
  color: #455776;
  gap: 3px;
  padding: 5px;
  border-radius: 12px;
}
.filters button {
  padding: 9px 15px;
  white-space: nowrap;
  font-size: 14px;
  border-radius: 9px;
}
.filters button[aria-pressed="true"] {
  background: white;
  color: #1d55d7;
  box-shadow: 0 2px 6px #26457a19;
}
.stage {
  margin-block: 22px;
}
.counter {
  margin-bottom: 16px;
  font-size: 13px;
  font-weight: 600;
}
.track {
  flex: 1;
  border-radius: 10px;
  height: 6px;
  background: #dce6f6;
  overflow: hidden;
}
.track div {
  background: #245cff;
  height: 100%;
  border-radius: inherit;
  transition: width 0.2s ease;
}

.scene {
  position: relative;
  perspective: 1800px;
}
.card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr);
  align-items: stretch;
  width: 100%;
  height: clamp(448px, 56svh, 530px);
  border-radius: 24px;
  transform-style: preserve-3d;
  transition:
    transform 0.45s ease,
    box-shadow 0.18s ease;
  box-shadow: 0 4px 12px #16306008;
}
.card:hover {
  box-shadow: 0 10px 24px rgb(15 23 42 / 9%);
}
.card.flipped {
  transform: rotateY(180deg);
}
.face {
  grid-area: 1 / 1;
  display: grid;
  grid-template-rows: minmax(0, 1fr);
  grid-template-columns: minmax(0, 1fr);
  place-items: center;
  min-width: 0;
  padding: 68px 24px 80px;
  background: #f5ae77 url("../assets/silk-road.svg") center bottom / 100% auto
    no-repeat;
  border-radius: inherit;
  -webkit-backface-visibility: hidden;
  backface-visibility: hidden;
  overflow-wrap: anywhere;
  text-align: center;
}
.front {
  transform: rotateY(0deg);
  color: #582d39;
}
.front strong,
.answer {
  max-height: 100%;
  overflow-y: auto;
}
.front strong {
  font:
    600 clamp(50px, 8vw, 88px)/1.2 "Songti SC",
    serif;
}
.front .long {
  font-size: clamp(32px, 5vw, 54px);
}
.back {
  transform: rotateY(180deg);
  padding-bottom: 32px;
}
.answer {
  display: grid;
  gap: 6px;
  width: min(540px, 100%);
  min-width: 0;
  padding: 20px 28px;
  background: #fffcf6fa;
  border-radius: 18px;
  box-shadow: 0 6px 30px #582d3924;
  font-weight: 500;
  line-height: 1.45;
}
.pinyin,
.pronunciation {
  color: #913c21;
}
.pinyin {
  font-size: 30px;
}
.meaning {
  font-size: 19px;
  font-weight: 600;
}
.example {
  margin-top: 8px;
  padding-top: 12px;
  border-top: 1px solid #ead7c6;
  font-size: 23px;
}
.pronunciation {
  font-size: 15px;
}
.status,
.delete {
  position: absolute;
  transition: opacity 0.12s ease;
  top: 16px;
  font-size: 13px;
  font-weight: 600;
  border-radius: 10px;
  padding: 10px 13px;
}
.status {
  left: 18px;
  background: #ffffffb5;
  pointer-events: none;
}
.delete {
  right: 18px;
  background: #fff9f4;
  color: #963747;
  gap: 7px;
  cursor: pointer;
  transition:
    opacity 0.12s ease,
    background-color 0.18s ease,
    color 0.18s ease,
    transform 0.18s ease,
    box-shadow 0.18s ease;
}
.delete:hover {
  background: #ffedf1;
  color: #be2445;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px #582d3924;
}
.turning .status,
.turning .delete {
  opacity: 0;
  pointer-events: none;
  transition: none;
}

.ratings {
  margin-top: 22px;
}
.ratings button {
  flex: 1;
  padding: 14px 0;
  font-size: 15px;
}
.learn {
  background: #ffebda;
  color: #984614;
}
.know {
  background: #d8f6eb;
  color: #087358;
}
.navigation {
  justify-content: center;
  margin: 14px 0;
  gap: 24px;
}
.navigation button {
  font-size: 14px;
  padding: 12px;
}
.navigation .shuffle {
  background: #245cff;
  color: white;
  padding-inline: 24px;
}
.ratings button:hover,
.navigation button:enabled:hover {
  filter: brightness(0.95);
}

@media (max-width: 780px) {
  .heading {
    align-items: stretch;
    flex-direction: column;
  }
  .filters {
    align-self: flex-start;
  }
  .front {
    padding-bottom: 25vw;
  }
}

@media (max-width: 600px) {
  .practice {
    margin: 18px auto;
  }
  h1 {
    font-size: 23px;
  }
  .stage {
    margin-top: 16px;
  }
  .filters {
    align-self: stretch;
    justify-content: space-around;
  }
  .filters button {
    padding: 9px 5px;
    gap: 5px;
    font-size: 13px;
  }
  .card {
    height: clamp(380px, 53svh, 465px);
  }
  .face {
    padding-inline: 12px;
    background-size: 130% auto;
  }
  .front {
    padding-bottom: min(38vw, 155px);
  }
  .front strong {
    font-size: 56px;
  }
  .back {
    padding-bottom: 24px;
  }
  .answer {
    padding: 15px;
  }
  .pinyin {
    font-size: 24px;
  }
  .example {
    font-size: 19px;
  }
  .pronunciation,
  .translation {
    font-size: 14px;
  }
  .status {
    left: 12px;
  }
  .delete {
    right: 12px;
  }
  .ratings {
    margin-top: 14px;
    gap: 8px;
  }
  .ratings button,
  .navigation button {
    font-size: 13px;
    gap: 5px;
  }
  .navigation {
    justify-content: space-between;
    gap: 4px;
  }
  .navigation button {
    padding: 12px 3px;
  }
  .navigation .shuffle {
    padding-inline: 10px;
  }
}

@media (max-width: 600px) and (max-height: 735px) {
  .practice {
    margin-block: 6px;
  }
  .heading {
    gap: 5px;
  }
  .stage,
  .ratings,
  .navigation {
    margin-block: 6px;
  }
  .counter {
    margin-bottom: 5px;
  }
  .ratings button,
  .navigation button {
    padding-block: 9px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .card,
  .track div,
  .delete {
    transition: none;
  }
  .delete:hover {
    transform: none;
  }
}
</style>
