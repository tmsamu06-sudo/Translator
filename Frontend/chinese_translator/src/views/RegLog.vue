<script setup>
import { useRouter } from "vue-router";
import { stateStore } from "../store/store";
import { computed, ref } from "vue";
import axios from "axios";

const router = useRouter();
const store = stateStore();

const login_mode = ref(true);

const reg_user = ref({
  name: "",
  email: "",
  password: "",
});
const pwd_again = ref("");

const reg_valid_name = ref(null);
const name_error = ref("");
const reg_valid_email = ref(null);
const email_error = ref("");
const reg_valid_password = ref(null);
const password_error = ref("");
const matching_password = ref(null);
const matching_error = ref("Two passwords do not match");

const register = async () => {
  if (reg_user.value.name.length == 0) {
    reg_valid_name.value = false;
    name_error.value = "Name is required";
    return;
  } else {
    reg_valid_name.value = true;
    name_error.value = "";
  }

  const regex =
    /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
  reg_valid_email.value = regex.test(reg_user.value.email);
  if (reg_valid_email.value == false) {
    email_error.value = "Invalid email";
    return;
  }

  if (reg_user.value.password.length < 8) {
    reg_valid_password.value = false;
    password_error.value = "Password must be at least 8 characters long";
    return;
  } else {
    reg_valid_password.value = true;
    password_error.value = "";
  }

  if (reg_user.value.password != pwd_again.value) {
    matching_password.value = false;
    return;
  } else {
    reg_valid_password.value = true;
    matching_password.value = true;

    try {
      const response = await axios.post(
        "http://127.0.0.1:8000/register",
        reg_user.value,
      );

      const userData = response.data.user;
      localStorage.setItem("user_hash", btoa(JSON.stringify(userData)));
      store.user = response.data.user;
      router.push("/");
    } catch (error) {
      reg_valid_email.value = false;
      email_error.value = error.response?.data?.detail || "Could not create your account. Please try again.";
    }
  }
};

const log_user = ref({
  email: "",
  password: "",
});

const log_valid_email = ref(null);
const log_email_error = ref("");
const log_valid_password = ref(null);
const log_password_error = ref("");

const login = async () => {
  log_valid_email.value = true;
  log_valid_password.value = true;
  const regex =
    /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
  log_valid_email.value = regex.test(log_user.value.email);
  if (log_valid_email.value == false) {
    log_email_error.value = "Invalid email";
    return;
  }

  if (log_user.value.password.length == 0) {
    log_valid_password.value = false;
    log_password_error.value = "Password required";
    return;
  }

  try {
    const response = await axios.post(
      "http://127.0.0.1:8000/login",
      log_user.value,
    );

    const userData = response.data.user;
    localStorage.setItem("user_hash", btoa(JSON.stringify(userData)));
    store.user = response.data.user;
    router.push("/");
  } catch (error) {
    log_valid_password.value = false;
    log_password_error.value = error.response?.data?.detail || "Could not sign in. Please try again.";
  }
};

const user = computed(() => login_mode.value ? log_user.value : reg_user.value);
const emailError = computed(() => login_mode.value
  ? !log_valid_email.value && log_email_error.value
  : !reg_valid_email.value && email_error.value);
const passwordError = computed(() => login_mode.value
  ? !log_valid_password.value && log_password_error.value
  : !reg_valid_password.value && password_error.value);

const visible = ref({ password: false, confirm: false });
const pending = ref(false);

function switchMode() {
  login_mode.value = !login_mode.value;
  visible.value = { password: false, confirm: false };
}

async function submit() {
  if (pending.value) return;
  pending.value = true;
  try {
    await (login_mode.value ? login() : register());
  } finally {
    pending.value = false;
  }
}
</script>

<template>
  <main class="auth">
    <aside>
      <div class="brand"><span>汉</span>ZiFlow</div>
      <div class="copy">
        <h2>Read Chinese.<br />Find your flow.</h2>
        <p>One story, one word at a time.</p>
      </div>
      <img src="../assets/lantern-street.svg" alt="" />
    </aside>

    <section>
      <h1>{{ login_mode ? "Welcome back" : "Create your account" }}</h1>
      <p>{{ login_mode ? "Sign in to continue learning Chinese" : "Start your Chinese learning journey" }}</p>

      <form :key="login_mode" novalidate @submit.prevent="submit">
        <div v-if="!login_mode">
          <label for="name">Full name</label>
          <input id="name" v-model="reg_user.name" autocomplete="name"
            placeholder="John Doe" :aria-invalid="reg_valid_name === false" />
          <small v-if="reg_valid_name === false" role="alert">{{ name_error }}</small>
        </div>
        <div>
          <label for="email">Email</label>
          <input id="email" v-model="user.email" type="email" autocomplete="email"
            placeholder="you@example.com" :aria-invalid="!!emailError" />
          <small v-if="emailError" role="alert">{{ emailError }}</small>
        </div>
        <div v-for="field in login_mode ? ['password'] : ['password', 'confirm']" :key="field">
          <label :for="field">{{ field === 'password' ? 'Password' : 'Confirm password' }}</label>
          <div class="password">
            <input v-if="field === 'password'" id="password" v-model="user.password"
              :type="visible.password ? 'text' : 'password'" placeholder="••••••••"
              :autocomplete="login_mode ? 'current-password' : 'new-password'"
              :aria-invalid="!!passwordError" />
            <input v-else id="confirm" v-model="pwd_again" autocomplete="new-password"
              :type="visible.confirm ? 'text' : 'password'" placeholder="••••••••"
              :aria-invalid="matching_password === false" />
            <button type="button" class="eye" :aria-controls="field"
              :aria-label="visible[field] ? 'Hide password' : 'Show password'"
              @click="visible[field] = !visible[field]">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
                <path d="M2 12Q12 -4 22 12Q12 28 2 12Z" />
                <circle cx="12" cy="12" r="3" />
                <path v-if="visible[field]" d="M4 4l16 16" />
              </svg>
            </button>
          </div>
          <small v-if="field === 'password' && passwordError" role="alert">{{ passwordError }}</small>
          <small v-if="field === 'confirm' && matching_password === false" role="alert">
            {{ matching_error }}
          </small>
        </div>
        <button class="submit" :disabled="pending">
          {{ login_mode ? "Sign in" : "Create account" }} <span aria-hidden="true">→</span>
        </button>
      </form>
      <p class="switch">
        {{ login_mode ? "Don't have an account?" : "Already have an account?" }}
        <button type="button" :disabled="pending" @click="switchMode">
          {{ login_mode ? "Sign up" : "Sign in" }}
        </button>
      </p>
    </section>
  </main>
</template>

<style scoped>
.auth {
  display: grid;
  grid-template-columns: 49% 51%;
  min-height: 100dvh;
  color: #152441;
  font-size: 15px;
  line-height: 1.45;
}

aside {
  position: relative;
  isolation: isolate;
  background: linear-gradient(155deg, #102f76 5%, #3166c4 64%, #7899e4);
  color: white;
  padding: clamp(32px, 5vw, 94px);
  overflow: hidden;
}

.brand, .brand span {
  display: flex;
  align-items: center;
  gap: var(--item-gap);
  font-size: 21px;
  font-weight: 750;
  letter-spacing: -.6px;
}

.brand span {
  background: white;
  color: #194491;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
}

.copy { margin-top: clamp(32px, 10vh, 150px); }

h2 {
  font-size: clamp(38px, min(4.7vw, 7.5vh), 83px);
  letter-spacing: -.05em;
  line-height: 1.05;
}

.copy p { margin-top: 20px; color: #e3edff; }

aside img {
  position: absolute;
  z-index: -1;
  bottom: 0;
  left: 0;
  width: 100%;
  height: 54%;
  object-fit: cover;
  object-position: center bottom;
}

section {
  width: min(90%, 470px);
  place-self: center;
  padding: 36px;
}

h1 { font-size: 32px; line-height: 1.2; letter-spacing: -1.1px; }
section p { margin-top: var(--item-gap); color: #62728a; }
form { display: grid; gap: var(--group-gap); margin-top: var(--group-gap); }
label { display: block; font-size: 14px; font-weight: 600; margin-bottom: var(--item-gap); }

input {
  width: 100%;
  border: 1px solid #dbe3ef;
  transition: border-color 0.15s ease;
  border-radius: 11px;
  color: inherit;
  padding: 13px 14px;
  font: inherit;
}

input::placeholder { color: #8594aa; }
input:focus { outline: none; border-color: #245cff; }
input[aria-invalid="true"] { border-color: #c33d46; }
input[aria-invalid="true"]:focus { border-color: #942334; }
@media (forced-colors: active) {
  input:focus { outline: 2px solid Highlight; }
}
small { display: block; margin-top: 5px; color: #b52634; }
button { cursor: pointer; border: 0; background: transparent; color: #245cff; font: inherit; font-weight: 600; }
button:focus-visible { outline: 3px solid #7dabff70; outline-offset: 2px; }
button:disabled { cursor: wait; opacity: .7; }
.password { position: relative; }
.password input { padding-right: 46px; }
.eye { position: absolute; inset: 0 3px 0 auto; width: 42px; color: #62728a; display: grid; place-items: center; }
.eye svg { width: 20px; }
.submit { padding: 14px; background: #245cff; color: white; border-radius: 11px; }
.submit:hover { background: #184ce0; }
.submit span { margin-left: 12px; }
.switch { font-size: 14px; text-align: center; margin-top: var(--group-gap); }
.switch button { margin-left: 4px; }
.switch button:hover { text-decoration: underline; }

@media (min-width: 851px) {
  aside {
    --inset: clamp(32px, min(5vw, 8vh), 94px);
    display: flex;
    flex-direction: column;
    padding: var(--inset) 0 0;
  }
  .brand, .copy { margin-inline: var(--inset); }
  .copy { margin-block: clamp(32px, 8vh, 120px) 12px; }
  aside img {
    position: static;
    flex: 1 0 30vw;
    min-height: 0;
    height: 0;
    mask-image: linear-gradient(transparent, black 11%);
  }
}

@media (min-width: 851px) and (min-aspect-ratio: 19/10) {
  aside { padding-top: 24px; }
  .copy { margin-block: 24px 0; }
  .copy p { margin-top: 10px; }
  h2 { font-size: 42px; }
}

@media (max-width: 850px) {
  .auth { grid-template-columns: 100%; grid-template-rows: auto 1fr; }
  aside { padding: 22px; }
  aside img {
    height: 100%;
    width: 60%;
    left: auto;
    right: 0;
    mask-image: linear-gradient(90deg, transparent, black 50%);
  }
  .copy { margin-top: 18px; }
  .copy p { display: none; }
  h2 { font-size: 25px; }
  section { width: min(100%, 470px); padding: 30px 22px; align-self: start; }
  h1 { font-size: 26px; }
  input { font-size: 16px; }
  .switch { font-size: 13px; }
}
</style>
