(function () {
  "use strict";

  // User dropdown menu
  const userMenuBtn = document.getElementById("sbUserMenuBtn");
  const userDropdown = document.getElementById("sbUserDropdown");

  if (userMenuBtn && userDropdown) {
    userMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const isOpen = userDropdown.classList.toggle("is-open");
      userMenuBtn.setAttribute("aria-expanded", String(isOpen));
    });

    document.addEventListener("click", (e) => {
      if (!userDropdown.contains(e.target) && !userMenuBtn.contains(e.target)) {
        userDropdown.classList.remove("is-open");
        userMenuBtn.setAttribute("aria-expanded", "false");
      }
    });
  }

  // Create Room Modal
  const openBtn = document.getElementById("openCreateRoomModalBtn");
  const backdrop = document.getElementById("createRoomModalBackdrop");
  const closeBtn = document.getElementById("closeCreateRoomModalBtn");
  const cancelBtn = document.getElementById("cancelCreateRoomBtn");
  const form = document.getElementById("createRoomForm");
  const submitBtn = document.getElementById("submitCreateRoomBtn");
  const submitLabel = document.getElementById("submitCreateRoomLabel");
  const formAlert = document.getElementById("createRoomFormAlert");

  const nameInput = document.getElementById("modalRoomName");
  const topicInput = document.getElementById("modalRoomTopic");
  const descInput = document.getElementById("modalRoomDescription");

  const errorName = document.getElementById("errorRoomName");
  const errorTopic = document.getElementById("errorRoomTopic");
  const errorDesc = document.getElementById("errorRoomDescription");

  let isSubmitting = false;

  function clearErrors() {
    [errorName, errorTopic, errorDesc].forEach((el) => {
      if (el) {
        el.textContent = "";
        el.classList.remove("is-visible");
      }
    });
    if (formAlert) {
      formAlert.textContent = "";
      formAlert.classList.remove("is-visible");
    }
  }

  function openModal() {
    if (!backdrop) return;
    clearErrors();
    backdrop.classList.add("is-open");
    backdrop.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (nameInput) {
      setTimeout(() => nameInput.focus(), 60);
    }
  }

  function closeModal() {
    if (!backdrop) return;
    backdrop.classList.remove("is-open");
    backdrop.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
  }

  if (openBtn && backdrop) {
    openBtn.addEventListener("click", openModal);
  }
  if (closeBtn) {
    closeBtn.addEventListener("click", closeModal);
  }
  if (cancelBtn) {
    cancelBtn.addEventListener("click", closeModal);
  }
  if (backdrop) {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        closeModal();
      }
    });
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && backdrop && backdrop.classList.contains("is-open")) {
      closeModal();
    }
  });

  if (form) {
    [nameInput, topicInput, descInput].forEach((input) => {
      if (input) {
        input.addEventListener("input", clearErrors);
      }
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (isSubmitting) return;

      clearErrors();

      const nameVal = (nameInput ? nameInput.value : "").trim();
      const topicVal = (topicInput ? topicInput.value : "").trim();
      let hasClientError = false;

      if (!nameVal) {
        if (errorName) {
          errorName.textContent = "Room name is required.";
          errorName.classList.add("is-visible");
        }
        hasClientError = true;
      }

      if (!topicVal) {
        if (errorTopic) {
          errorTopic.textContent = "Please select or enter a topic.";
          errorTopic.classList.add("is-visible");
        }
        hasClientError = true;
      }

      if (hasClientError) return;

      isSubmitting = true;
      if (submitBtn) submitBtn.disabled = true;
      if (submitLabel) submitLabel.textContent = "Creating...";

      try {
        const formData = new FormData(form);
        const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
        const response = await fetch(form.action, {
          method: "POST",
          body: formData,
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            "X-CSRFToken": csrfInput ? csrfInput.value : "",
          },
          credentials: "same-origin",
        });

        const contentType = response.headers.get("content-type") || "";
        if (!contentType.includes("application/json")) {
          throw new Error("Unexpected response from server.");
        }

        const data = await response.json();

        if (!response.ok || !data.success) {
          const errors = data.errors || {};
          if (errors.name && errorName) {
            errorName.textContent = errors.name;
            errorName.classList.add("is-visible");
          }
          if (errors.topic && errorTopic) {
            errorTopic.textContent = errors.topic;
            errorTopic.classList.add("is-visible");
          }
          if (errors.description && errorDesc) {
            errorDesc.textContent = errors.description;
            errorDesc.classList.add("is-visible");
          }
          if (!errors.name && !errors.topic && !errors.description && formAlert) {
            formAlert.textContent = data.error || "Could not create room. Please try again.";
            formAlert.classList.add("is-visible");
          }
          return;
        }

        // Success: prepend new room card & update counts
        const roomList = document.getElementById("sbRoomList");
        const emptyState = document.getElementById("sbEmptyState");
        if (emptyState) emptyState.remove();

        if (roomList && data.card_html) {
          roomList.insertAdjacentHTML("afterbegin", data.card_html);
        }

        const roomCountEl = document.getElementById("sbRoomCount");
        if (roomCountEl && typeof data.room_count === "number") {
          roomCountEl.textContent = String(data.room_count);
        }
        const allRoomsCountEl = document.getElementById("sbAllRoomsCount");
        if (allRoomsCountEl && typeof data.room_count === "number") {
          allRoomsCountEl.textContent = String(data.room_count);
        }
        const joinedCountEl = document.getElementById("sbJoinedRoomsCount");
        if (joinedCountEl && typeof data.joined_rooms_count === "number") {
          joinedCountEl.textContent = String(data.joined_rooms_count);
        }

        form.reset();
        closeModal();
      } catch (err) {
        if (formAlert) {
          formAlert.textContent = "Something went wrong while creating the room. Please try again.";
          formAlert.classList.add("is-visible");
        }
      } finally {
        isSubmitting = false;
        if (submitBtn) submitBtn.disabled = false;
        if (submitLabel) submitLabel.textContent = "Create room";
      }
    });
  }

  // Inline Join Room handling
  document.addEventListener("submit", async (e) => {
    const joinForm = e.target.closest(".sb-join-form");
    if (!joinForm) return;
    e.preventDefault();

    const btn = joinForm.querySelector("button[type='submit']");
    if (btn) btn.disabled = true;

    try {
      const formData = new FormData(joinForm);
      const csrfInput = joinForm.querySelector('input[name="csrfmiddlewaretoken"]');
      const response = await fetch(joinForm.action, {
        method: "POST",
        body: formData,
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": csrfInput ? csrfInput.value : "",
        },
        credentials: "same-origin",
      });

      const data = await response.json();
      if (response.ok && data.success) {
        const card = joinForm.closest(".sb-room-card");
        const roomId = joinForm.dataset.roomId;
        if (card && typeof data.participants_count === "number") {
          const countEl = card.querySelector(".sb-room-studying-count");
          if (countEl) countEl.textContent = String(data.participants_count);
        }
        const joinedCountEl = document.getElementById("sbJoinedRoomsCount");
        if (joinedCountEl && typeof data.joined_rooms_count === "number") {
          joinedCountEl.textContent = String(data.joined_rooms_count);
        }

        const joinedLink = document.createElement("a");
        joinedLink.href = `/room/${roomId}/`;
        joinedLink.className = "sb-join-btn is-joined";
        joinedLink.innerHTML =
          '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg> Joined';
        joinForm.replaceWith(joinedLink);
      } else if (btn) {
        btn.disabled = false;
      }
    } catch (_) {
      if (btn) btn.disabled = false;
    }
  });
})();
