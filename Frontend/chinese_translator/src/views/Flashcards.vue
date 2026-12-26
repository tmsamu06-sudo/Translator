<script setup>
import { ref, onMounted, onUnmounted, computed, watch } from "vue";
import { stateStore } from "../store/store";
import { useRoute } from "vue-router";

const store = stateStore();
const route = useRoute();
const doc = computed(() => store.getDocumentById(Number(route.params.id)));

const filteredList = ref([]);
const currentWordIndex = ref(0);
const activeBtnIndex = ref(0);
const options = ref(["All", "Still learning", "Known"]);
const flipped = ref(false);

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

const stillLearning = () => {
  if (!currentCard.value) return;

  currentCard.value.known = false;

  if (activeBtnIndex.value !== 0) {
    setActiveBtnIndex(activeBtnIndex.value);
  } else {
    changeIndex("pos");
  }
};

const setKnown = () => {
  if (!currentCard.value) return;

  currentCard.value.known = true;

  if (activeBtnIndex.value !== 0) {
    setActiveBtnIndex(activeBtnIndex.value);
  } else {
    changeIndex("pos");
  }
};

const shuffle = () => {
  const currentList = getCurrentList();
  if (currentList.length === 0) return;

  const shuffled = [...currentList];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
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

onMounted(() => window.addEventListener("keydown", handleKeydown));
onUnmounted(() => window.removeEventListener("keydown", handleKeydown));
</script>

<template>
  <div v-if="doc" class="content">
    <div class="top">
      <h1>Flashcards</h1>
      <p class="remaining" v-if="activeBtnIndex == 0">
        {{ currentWordIndex + 1 }} / {{ doc.flashcard_words?.length ?? 0 }}
      </p>
      <p class="remaining" v-else>
        {{ currentWordIndex + 1 }} / {{ filteredList.length }}
      </p>
      <div class="filter-group">
        <button
          v-for="(option, index) in options"
          :key="index"
          class="filterbutton"
          :class="{ active: index == activeBtnIndex }"
          @click="setActiveBtnIndex(index)"
        >
          {{ option }}
        </button>
      </div>
    </div>
    <div class="flashcards" v-if="currentCard">
      <div
        class="card"
        :class="{ flipped: flipped }"
        @click="flipped = !flipped"
      >
        <div class="front">
          <h1 class="word-text">{{ currentCard.word }}</h1>
        </div>
        <div class="back">
          <p class="pinyin">{{ currentCard.pinyin || "pin yin" }}</p>
          <p class="meaning">{{ currentCard.meaning }}</p>
          <hr />
          <p class="example">{{ currentCard.example }}</p>
        </div>
      </div>
    </div>

    <div class="progress">
      <button class="dont-know progressbtn" @click="stillLearning">
        <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M6 6L18 18M18 6L6 18"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
        </svg>
        Still learning
      </button>
      <div class="center">
        <button class="shuffle" @click="shuffle">
          <svg fill="none" stroke="black" viewBox="0 0 24 24">
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            ></path>
          </svg>
          Shuffle
        </button>
      </div>
      <button class="know progressbtn" @click="setKnown">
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
        Know
      </button>
    </div>
    <div class="bottom">
      <p>Use arrow buttons to navigate</p>
    </div>
  </div>
  <div v-else class="content empty-state">
    Select a document from Home to open its vocabulary.
  </div>
</template>

<style scoped>
.empty-state {
  justify-content: center;
  color: #64748b;
}

.content {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.top {
  width: 100%;
  display: flex;
  justify-content: space-around;
  margin-top: 20px;
  flex-wrap: wrap;
  gap: 15px;
  padding: 0 20px;
}

.remaining {
  margin-top: 10px;
}

h1 {
  font-weight: 600;
}

.filter-group {
  background-color: oklch(96.7% 0.003 264.542);
  display: flex;
  align-items: center;
  padding: 7px;
  border-radius: 8px;
  gap: 5px;
}

.filterbutton {
  padding: 5px 10px;
  border: none;
  outline: none;
  cursor: pointer;
  transition: 0.2s ease;
  background: none;
  border-radius: 5px;
}

.filterbutton.active {
  background-color: white;
  box-shadow:
    0 1px 3px 0 rgb(0 0 0 / 0.1),
    0 1px 2px -1px rgb(0 0 0 / 0.1);
}

.flashcards {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  height: 60vh;
  margin-top: 30px;
  perspective: 2000px;
  padding: 20px 0px;
}

.card {
  position: relative;
  width: 50%;
  height: 100%;
  cursor: pointer;
  transform-style: preserve-3d;
  transition: 0.6s ease;
  border-radius: 12px;
  box-shadow: 0px 5px 20px rgba(0, 0, 0, 0.25);
}

.card.flipped {
  transform: rotateY(180deg);
}

.front,
.back {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  border-radius: 12px;
  background: white;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
}

.front {
  transform: rotateY(0deg);
}

.back {
  transform: rotateY(180deg);
}

.word-text {
  font-size: clamp(30px, 8vw, 100px);
  color: black;
  font-weight: normal;
  word-break: break-word;
  padding: 20px;
  text-align: center;
}

.pinyin {
  font-size: clamp(20px, 5vw, 50px);
  color: rgb(82, 82, 82);
}

.meaning {
  font-size: clamp(20px, 5vw, 50px);
  margin: 20px;
  text-align: center;
}

hr {
  width: 80%;
  opacity: 0.3;
}

.example {
  margin: 20px;
  font-size: clamp(14px, 3vw, 25px);
  font-style: italic;
  word-break: break-word;
  padding: 0 20px;
  text-align: center;
}

.progress {
  display: flex;
  margin-top: 60px;
  gap: 30px;
  flex-wrap: wrap;
  justify-content: center;
}

.progress button {
  cursor: pointer;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 500;
  width: 200px;
  height: 50px;
  transition: 0.2s ease;
  gap: 8px;
}

.dont-know {
  background-color: red;
}

.dont-know:hover {
  background-color: rgb(236, 0, 0);
}

.know {
  background-color: rgb(39, 195, 39);
}

.know:hover {
  background-color: rgb(39, 170, 33);
}

svg {
  width: 24px;
  height: 24px;
}

.center button {
  color: black;
  background-color: #f0f0f0;
}

.center button:hover {
  background: rgb(221, 221, 221);
}

.bottom {
  margin-top: 30px;
  opacity: 0.5;
  margin-bottom: 20px;
}

@media (max-width: 768px) {
  .card {
    width: 90%;
  }

  .progress {
    gap: 15px;
  }

  .progress button {
    width: 160px;
  }
}
</style>
