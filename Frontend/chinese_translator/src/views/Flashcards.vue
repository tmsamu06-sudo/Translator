<script setup>
import { computed, ref } from "vue";
import { stateStore } from "../store/store";

const store = stateStore();
const search = ref("");

const sets = computed(() =>
  store.documents
    .filter((doc) => doc.flashcard_words.length)
    .map((doc) => {
      const cards = doc.flashcard_words;
      const known = cards.filter((card) => card.known === true).length;
      const learning = cards.filter((card) => card.known === false).length;
      const fresh = cards.length - known - learning;
      return {
        id: doc.id,
        title: doc.title,
        opened: Date.parse(doc.flashcards_last_opened) || 0,
        cards,
        preview: cards.find((card) => card.known !== true) ?? cards[0],
        known,
        learning,
        total: cards.length,
        counts: `${known} known · ${learning} still learning · ${fresh} new`,
      };
    })
    .sort((a, b) => b.opened - a.opened),
);

const featured = computed(() =>
  search.value.trim()
    ? null
    : sets.value.find((set) => set.opened && set.known < set.total),
);

const visibleSets = computed(() => {
  const query = search.value.trim().toLowerCase();
  if (!query) return sets.value;

  const matches = (text) => text?.toLowerCase().includes(query);
  return sets.value.filter(
    (set) =>
      matches(set.title) ||
      set.cards.some(
        (card) =>
          matches(card.word) || matches(card.pinyin) || matches(card.meaning),
      ),
  );
});

async function retry() {
  try {
    await store.fetchDocuments(store.user.id);
  } catch (error) {
    console.error("Could not reload vocabulary:", error);
  }
}
</script>

<template>
  <main class="workspace library vocabulary">
    <div class="heading">
      <h1>Vocabulary</h1>
      <div class="legend">
        <span>Known</span>
        <span>Still learning</span>
        <span>New</span>
      </div>
      <input
        v-model="search"
        type="search"
        placeholder="Search sets or words"
        aria-label="Search sets or words"
      />
    </div>

    <p v-if="!store.documentsLoaded" class="message" role="status">
      Loading vocabulary…
    </p>
    <p v-else-if="store.documentsLoadFailed" class="message" role="alert">
      Could not load vocabulary. <button @click="retry">Try again</button>
    </p>
    <p v-else-if="!sets.length" class="message">
      Add a word to flashcards while reading a document to start studying.
    </p>
    <p v-else-if="!visibleSets.length" class="message" role="status">
      No matching sets or words.
    </p>

    <template v-else>
      <section v-if="featured" class="hero">
        <div class="intro">
          <h2 class="label">Continue studying</h2>
          <h3 class="hero-title" :title="featured.title">{{ featured.title }}</h3>
          <p class="metadata">{{ featured.counts }}</p>
          <RouterLink class="open" :to="`/flashcards/${featured.id}`">
            Review set <span aria-hidden="true">→</span>
          </RouterLink>
        </div>
        <div class="stack">
          <strong class="word" lang="zh">{{ featured.preview.word }}</strong>
          <span class="pinyin">{{ featured.preview.pinyin }}</span>
        </div>
      </section>

      <section class="other-sets">
        <h2 class="section-title">{{ search.trim() ? "Search results" : "All sets" }}</h2>
        <div class="grid">
          <RouterLink
            v-for="set in visibleSets"
            :key="set.id"
            class="tile set"
            :to="`/flashcards/${set.id}`"
            :title="set.title"
          >
            <div class="cover">
              <span class="badge"
                >{{ set.total }} {{ set.total === 1 ? "card" : "cards" }}</span
              >
              <strong class="word" lang="zh">{{ set.preview.word }}</strong>
              <span class="pinyin">{{ set.preview.pinyin }}</span>
            </div>
            <div class="details">
              <h3 class="title">{{ set.title }}</h3>
              <p class="metadata">{{ set.known }} / {{ set.total }} known</p>
              <span aria-hidden="true">→</span>
            </div>
            <div
              class="progress"
              role="img"
              :aria-label="set.counts"
              :title="set.counts"
            >
              <i
                class="known"
                :style="{ width: (set.known / set.total) * 100 + '%' }"
              ></i>
              <i
                class="learning"
                :style="{ width: (set.learning / set.total) * 100 + '%' }"
              ></i>
            </div>
          </RouterLink>
        </div>
      </section>
    </template>
  </main>
</template>

<style scoped>
.vocabulary {
  --known: #255aff;
  --learning: #f6a832;
  --new: #cedaeb;
}

.hero,
.legend,
.legend span {
  display: flex;
  align-items: center;
  gap: var(--group-gap);
}

.hero {
  justify-content: space-between;
  background: #173b88;
}

.legend {
  flex-wrap: wrap;
  font-size: 13px;
  color: #466088;
}

.legend span {
  gap: var(--item-gap);
}

.legend span::before {
  content: "";
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--known);
}

.legend span:nth-child(2)::before {
  background: var(--learning);
}

.legend span:last-child::before {
  background: var(--new);
}

.stack,
.cover {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  place-items: center;
  align-content: center;
  gap: var(--item-gap);
}

.stack {
  flex: 0 0 31%;
  min-width: 0;
  height: 149px;
  margin-right: 50px;
  background: white;
  color: #1945a5;
  border-radius: 12px;
  transform: rotate(-5deg);
  box-shadow:
    9px 9px #a5c7ff,
    18px 18px #578bea;
}

.set { padding: 13px; }

.cover {
  background: #e2f5f0;
  color: #107866;
}

.set:nth-child(3n + 2) .cover {
  background: #fff0e6;
  color: #b44f19;
}

.set:nth-child(3n) .cover {
  background: #f0ebff;
  color: #7553bd;
}

.details {
  position: relative;
  padding-right: 26px;
  margin: 12px 5px;
}

.details span {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  color: #255aff;
  font-size: 21px;
}

.progress {
  height: 7px;
  margin: 0 5px 5px;
  border-radius: 8px;
  display: flex;
  overflow: hidden;
  background: var(--new);
}

.intro { min-width: 0; }

a {
  color: inherit;
  text-decoration: none;
}
.title,
.word,
.pinyin {
  max-width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.details .metadata { margin-top: var(--item-gap); }
.word,
.pinyin {
  padding-inline: 8px;
}
.word {
  font-size: 38px;
  line-height: 1.15;
}
.pinyin {
  font-size: 14px;
}
.cover {
  padding-top: 18px;
}
.known {
  background: var(--known);
}
.learning {
  background: var(--learning);
}
.badge { top: 10px; }

.message {
  padding: 40px 0;
  text-align: center;
  color: #466088;
}
.message button {
  color: #1945a5;
  cursor: pointer;
  background: none;
  border: 0;
  font: inherit;
}

@media (max-width: 600px) {
  .stack .pinyin {
    padding-inline: 3px;
  }
  .pinyin {
    font-size: 12px;
  }
  .word {
    font-size: clamp(22px, 6vw, 30px);
  }
  .details {
    margin: 12px 2px;
    padding-right: 20px;
  }
  .badge { top: 6px; }
  .stack {
    flex-basis: 33%;
    height: 100px;
    margin-right: 10px;
    box-shadow:
      5px 5px #a5c7ff,
      10px 10px #578bea;
  }

  .set { padding: 8px; }
  .cover { padding-top: 22px; }
}
</style>
