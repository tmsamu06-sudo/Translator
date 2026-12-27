<script setup>
import { useRouter } from "vue-router";
import { stateStore } from "../store/store";
import { ref } from "vue";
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
      email_error.value = error.response.data.detail;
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
    console.log(error.response.data);
  }
};
</script>
<template>
  <div class="content">
    <div class="top-texts" :class="{ register: login_mode == false }">
      <div class="logo">汉</div>
      <h1 v-if="login_mode">Welcome back</h1>
      <h1 v-else>Create your account</h1>
      <p v-if="login_mode">Sign in to continue learning Chinese</p>
      <p v-else>Start your Chinese learning journey</p>
    </div>
    <div class="container" v-if="login_mode">
      <form @submit.prevent="login">
        <label for="email" :class="{ invalid_label: log_valid_email == false }"
          >Email</label
        >
        <input
          type="email"
          id="email"
          v-model="log_user.email"
          placeholder="you@example.com"
          :class="{ invalid_input: log_valid_email == false }"
        />
        <span v-if="log_valid_email == false">{{ log_email_error }}</span>
        <div class="upper-text">
          <label
            for="password"
            :class="{ invalid_label: log_valid_password == false }"
            >Password</label
          >
          <RouterLink to="#">Forgot?</RouterLink>
        </div>
        <input
          type="password"
          id="password"
          v-model="log_user.password"
          placeholder="••••••••"
          :class="{ invalid_input: log_valid_password == false }"
        />
        <span v-if="log_valid_password == false">{{ log_password_error }}</span>
        <input type="submit" value="Sign in" class="button" />
      </form>
      <hr />
      <div class="down-text">
        <p>Don't have an account?</p>
        <p class="sign-btn" @click="login_mode = false">Sign up</p>
      </div>
    </div>
    <div class="container" :class="{ register: login_mode == false }" v-else>
      <form @submit.prevent="register">
        <label for="name" :class="{ invalid_label: reg_valid_name == false }"
          >Full Name</label
        >
        <input
          type="text"
          id="name"
          placeholder="John Doe"
          v-model="reg_user.name"
          :class="{ invalid_input: reg_valid_name == false }"
        />
        <span class="name_error" v-if="reg_valid_name == false">{{
          name_error
        }}</span>
        <label for="email" :class="{ invalid_label: reg_valid_email == false }"
          >Email</label
        >
        <input
          type="email"
          id="email"
          placeholder="you@example.com"
          v-model="reg_user.email"
          :class="{ invalid_input: reg_valid_email == false }"
        />
        <span class="email_error" v-if="reg_valid_email == false">{{
          email_error
        }}</span>
        <label
          for="password"
          :class="{ invalid_label: reg_valid_password == false }"
          >Password</label
        >
        <input
          type="password"
          id="password"
          placeholder="••••••••"
          v-model="reg_user.password"
          :class="{ invalid_input: reg_valid_password == false }"
        />
        <span class="password_error" v-if="reg_valid_password == false">{{
          password_error
        }}</span>
        <label
          for="pwd_again"
          :class="{ invalid_label: matching_password == false }"
          >Confirm Password</label
        >
        <input
          type="password"
          id="pwd_again"
          placeholder="••••••••"
          v-model="pwd_again"
          :class="{ invalid_input: matching_password == false }"
        />
        <span class="password_error" v-if="matching_password == false">{{
          matching_error
        }}</span>
        <input type="submit" value="Create Account" class="button" />
      </form>
      <hr />
      <div class="down-text">
        <p>Already have an account?</p>
        <p class="sign-btn" @click="login_mode = true">Sing in</p>
      </div>
    </div>
  </div>
  <!--   <p v-if="login_mode">
        By continuing, you agree to our Terms of Service and Privacy Policy
    </p>
    <p v-else>
        By creating an account, you agree to our Terms of Service and Privacy Policy
    </p> -->
</template>
<style scoped>
.content {
  width: 100%;
  min-height: 100vh;
  min-height: 100dvh;
  padding: 20px 16px;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-direction: column;
}

.logo {
  background-color: oklch(0.546 0.245 262.881);
  width: 60px;
  height: 60px;
  display: grid;
  place-items: center;
  margin-inline: auto;
  color: white;
  border-radius: 12px;
  font-size: 28px;
  font-weight: 400;
}

h1,
p {
  text-align: center;
  margin-top: 20px;
}

h1 {
  font-weight: 500;
  font-size: clamp(24px, 6vw, 32px);
}

.container {
  border: 1px solid oklch(0.928 0.006 264.531);
  border-radius: 12px;
  width: min(100%, 454px);
  padding: 15px clamp(16px, 5vw, 35px);
  margin-top: 30px;
}

form {
  display: flex;
  flex-direction: column;
}

.container.register {
  margin-top: 10px;
}

label {
  margin-top: 25px;
}

label.invalid_label {
  color: red;
}

.upper-text {
  margin-top: 20px;
}

input {
  margin-top: 10px;
  padding: 14px;
  width: 100%;
  min-width: 0;
  border-radius: 8px;
  outline: none;
  border: 1px solid #ccc;
  font-size: 17px;
}

input.invalid_input {
  border: 2px solid red;
}

input:focus {
  border: 2px solid oklch(62.3% 0.214 259.815);
}

span {
  margin-top: 5px;
  color: red;
}

.upper-text a {
  float: right;
  text-decoration: none;
  color: oklch(0.546 0.245 262.881);
}

.button {
  padding: 14px;
  margin-top: 40px;
  border-radius: 8px;
  font-size: 18px;
  border: none;
  background-color: oklch(0.546 0.245 262.881);
  cursor: pointer;
  color: white;
  transition: 0.2s ease;
}

.button:hover {
  background-color: oklch(47.099% 0.20635 262.866);
}

hr {
  margin-top: 25px;
  opacity: 0.2;
}

.down-text {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 16px 0;
}

.sign-btn {
  color: oklch(0.546 0.245 262.881);
  cursor: pointer;

}

.down-text p { margin: 0; }

.register h1,
.top-texts p {
  margin: 10px;
}

.register .logo {
  margin-top: 15px;
}
</style>
