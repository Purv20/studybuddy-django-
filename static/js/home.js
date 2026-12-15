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

  // Shared helpers
  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function getCsrfToken(formEl) {
    const input = formEl ? formEl.querySelector('input[name="csrfmiddlewaretoken"]') : null;
    if (input && input.value) return input.value;
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function setFieldError(el, msg) {
    if (!el) return;
    el.textContent = msg || "";
    el.classList.toggle("is-visible", Boolean(msg));
  }

  // ========== Desktop Browse Topics: Independent Expand & Search ==========
  (function initDesktopBrowseTopics() {
    const section = document.getElementById("sbBrowseTopicsSection");
    if (!section) return;

    const list = document.getElementById("sbBrowseTopicsList");
    const allRoomsItem = document.getElementById("sbAllRoomsItem");
    const moreBtn = document.getElementById("sbMoreTopicsBtn");
    const moreLabel = document.getElementById("sbMoreTopicsLabel");
    const searchToggleBtn = document.getElementById("sbTopicsSearchToggleBtn");
    const searchWrap = document.getElementById("sbTopicsSearchWrap");
    const filterInput = document.getElementById("sbTopicFilterInput");
    const emptyState = document.getElementById("sbTopicsEmpty");
    const iconSearch = searchToggleBtn ? searchToggleBtn.querySelector(".sb-icon-search") : null;
    const iconClose = searchToggleBtn ? searchToggleBtn.querySelector(".sb-icon-close") : null;

    let isExpanded = false;
    let isSearchOpen = false;

    function renderTopicsState() {
      if (!list) return;
      const query = isSearchOpen && filterInput ? filterInput.value.trim().toLowerCase() : "";
      const isFiltering = query.length > 0;
      const items = list.querySelectorAll(".sb-topic-filter-item");
      let visibleCount = 0;

      if (allRoomsItem) {
        allRoomsItem.hidden = isFiltering;
      }

      items.forEach((item) => {
        if (isFiltering) {
          const name = item.dataset.topicName || "";
          const matches = name.includes(query);
          item.hidden = !matches;
          if (matches) visibleCount += 1;
        } else {
          const isExtra = item.dataset.extra === "true";
          const shouldShow = !isExtra || isExpanded;
          item.hidden = !shouldShow;
          if (shouldShow) visibleCount += 1;
        }
      });

      if (emptyState) {
        emptyState.hidden = !(isFiltering && visibleCount === 0);
      }

      if (moreBtn) {
        moreBtn.hidden = isFiltering;
        moreBtn.setAttribute("aria-expanded", String(isExpanded));
        if (moreLabel) {
          moreLabel.textContent = isExpanded ? "Show less" : "More topics";
        }
      }
    }

    if (moreBtn) {
      moreBtn.addEventListener("click", () => {
        isExpanded = !isExpanded;
        renderTopicsState();
      });
    }

    if (searchToggleBtn && searchWrap && filterInput) {
      searchToggleBtn.addEventListener("click", () => {
        isSearchOpen = !isSearchOpen;
        searchWrap.hidden = !isSearchOpen;
        searchToggleBtn.setAttribute("aria-expanded", String(isSearchOpen));
        searchToggleBtn.setAttribute(
          "aria-label",
          isSearchOpen ? "Close topic search" : "Search topics"
        );
        if (iconSearch) iconSearch.hidden = isSearchOpen;
        if (iconClose) iconClose.hidden = !isSearchOpen;

        if (isSearchOpen) {
          setTimeout(() => filterInput.focus(), 20);
        } else {
          filterInput.value = "";
          renderTopicsState();
        }
      });

      filterInput.addEventListener("input", renderTopicsState);
    }

    renderTopicsState();
  })();

  // ========== Mobile Expandable Topics Panel ==========
  function initMobileTopicsPanel() {
    const toggleBtn = document.getElementById("sbMobileTopicsBtn");
    const panel = document.getElementById("sbMobileTopicsPanel");
    const closeBtn = document.getElementById("sbMobileCloseTopicsBtn");
    const filterInput = document.getElementById("sbMobileTopicFilterInput");
    const list = document.getElementById("sbMobileTopicsList");
    const emptyState = document.getElementById("sbMobileTopicsEmpty");

    if (!toggleBtn || !panel) return;

    function filterTopics() {
      if (!list) return;
      const query = (filterInput ? filterInput.value : "").trim().toLowerCase();
      const items = list.querySelectorAll(".sb-topic-filter-item");
      let visibleCount = 0;

      items.forEach((item) => {
        const name = item.dataset.topicName || "";
        const matches = !query || name.includes(query);
        item.hidden = !matches;
        if (matches) visibleCount += 1;
      });

      if (emptyState) {
        emptyState.hidden = visibleCount > 0;
      }
    }

    function openPanel() {
      panel.hidden = false;
      toggleBtn.setAttribute("aria-expanded", "true");
      if (filterInput) {
        filterInput.value = "";
        filterTopics();
        setTimeout(() => filterInput.focus(), 30);
      }
    }

    function closePanel() {
      panel.hidden = true;
      toggleBtn.setAttribute("aria-expanded", "false");
      if (filterInput) {
        filterInput.value = "";
        filterTopics();
      }
    }

    toggleBtn.addEventListener("click", () => {
      if (panel.hidden) {
        openPanel();
      } else {
        closePanel();
      }
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        closePanel();
        toggleBtn.focus();
      });
    }

    if (filterInput) {
      filterInput.addEventListener("input", filterTopics);
    }
  }

  initMobileTopicsPanel();

  // ========== Dynamic Main Search Suggestions ==========
  const searchInput = document.getElementById("sbMainSearchInput");
  const searchDropdown = document.getElementById("sbSearchDropdown");
  const searchForm = searchInput ? searchInput.closest("form") : null;
  const suggestionsUrl = searchForm ? searchForm.dataset.suggestionsUrl : "";

  if (searchInput && searchDropdown && suggestionsUrl) {
    let debounceTimer = null;
    let activeController = null;
    let activeIndex = -1;

    function closeSearchDropdown() {
      searchDropdown.hidden = true;
      searchDropdown.innerHTML = "";
      searchInput.setAttribute("aria-expanded", "false");
      activeIndex = -1;
    }

    function renderGroup(label, itemsHtml) {
      if (!itemsHtml) return "";
      return `
        <div class="sb-search-group">
          <div class="sb-search-group__label">${escapeHtml(label)}</div>
          ${itemsHtml}
        </div>
      `;
    }

    function renderSuggestions(data, query) {
      const topics = data.topics || [];
      const rooms = data.rooms || [];
      const people = data.people || [];

      if (!topics.length && !rooms.length && !people.length) {
        searchDropdown.innerHTML = `<div class="sb-search-empty">No results found for "${escapeHtml(query)}"</div>`;
        searchDropdown.hidden = false;
        searchInput.setAttribute("aria-expanded", "true");
        activeIndex = -1;
        return;
      }

      const topicsHtml = topics
        .map(
          (t) => `
          <a href="${escapeHtml(t.url)}" class="sb-search-item" role="option">
            <span class="sb-search-item__main">
              <span class="sb-search-item__title"># ${escapeHtml(t.name)}</span>
            </span>
            <span class="sb-search-item__meta">${escapeHtml(t.room_count)} room${t.room_count === 1 ? "" : "s"}</span>
          </a>`
        )
        .join("");

      const roomsHtml = rooms
        .map(
          (r) => `
          <a href="${escapeHtml(r.url)}" class="sb-search-item" role="option">
            <span class="sb-search-item__main">
              <span class="sb-search-item__title">${escapeHtml(r.name)}</span>
            </span>
            <span class="sb-search-item__meta">${escapeHtml(r.topic_name || r.host_username)}</span>
          </a>`
        )
        .join("");

      const peopleHtml = people
        .map(
          (p) => `
          <a href="${escapeHtml(p.url)}" class="sb-search-item" role="option">
            <span class="sb-search-item__main">
              <span class="sb-search-item__title">${escapeHtml(p.display_name)}</span>
            </span>
            <span class="sb-search-item__meta">@${escapeHtml(p.username)}</span>
          </a>`
        )
        .join("");

      searchDropdown.innerHTML =
        renderGroup("Topics", topicsHtml) +
        renderGroup("Rooms", roomsHtml) +
        renderGroup("People", peopleHtml);
      searchDropdown.hidden = false;
      searchInput.setAttribute("aria-expanded", "true");
      activeIndex = -1;
    }

    async function fetchSuggestions(query) {
      if (activeController) {
        activeController.abort();
      }
      activeController = new AbortController();

      try {
        const res = await fetch(`${suggestionsUrl}?q=${encodeURIComponent(query)}`, {
          headers: { "X-Requested-With": "XMLHttpRequest" },
          credentials: "same-origin",
          signal: activeController.signal,
        });
        if (!res.ok) return;
        const data = await res.json();
        if (searchInput.value.trim() === query) {
          renderSuggestions(data, query);
        }
      } catch (err) {
        if (err && err.name !== "AbortError") {
          closeSearchDropdown();
        }
      }
    }

    searchInput.addEventListener("input", () => {
      const query = searchInput.value.trim();
      clearTimeout(debounceTimer);
      if (!query) {
        if (activeController) activeController.abort();
        closeSearchDropdown();
        return;
      }
      debounceTimer = setTimeout(() => fetchSuggestions(query), 180);
    });

    searchInput.addEventListener("focus", () => {
      const query = searchInput.value.trim();
      if (query && searchDropdown.innerHTML.trim()) {
        searchDropdown.hidden = false;
        searchInput.setAttribute("aria-expanded", "true");
      }
    });

    searchInput.addEventListener("keydown", (e) => {
      if (searchDropdown.hidden) return;
      const items = Array.from(searchDropdown.querySelectorAll(".sb-search-item"));
      if (!items.length) {
        if (e.key === "Escape") closeSearchDropdown();
        return;
      }

      if (e.key === "ArrowDown") {
        e.preventDefault();
        activeIndex = (activeIndex + 1) % items.length;
        items.forEach((el, idx) => el.classList.toggle("is-active", idx === activeIndex));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        activeIndex = (activeIndex - 1 + items.length) % items.length;
        items.forEach((el, idx) => el.classList.toggle("is-active", idx === activeIndex));
      } else if (e.key === "Enter" && activeIndex >= 0 && items[activeIndex]) {
        e.preventDefault();
        window.location.href = items[activeIndex].href;
      } else if (e.key === "Escape") {
        closeSearchDropdown();
      }
    });

    document.addEventListener("click", (e) => {
      if (!searchForm.contains(e.target)) {
        closeSearchDropdown();
      }
    });
  }

  // ========== Delete Confirmation Modal ==========
  const deleteBackdrop = document.getElementById("confirmDeleteModalBackdrop");
  const deleteForm = document.getElementById("confirmDeleteForm");
  const deleteTitle = document.getElementById("confirmDeleteModalTitle");
  const deleteDesc = document.getElementById("confirmDeleteModalDesc");
  const deletePreview = document.getElementById("confirmDeletePreview");
  const deleteAlert = document.getElementById("confirmDeleteAlert");
  const deleteCloseBtn = document.getElementById("closeConfirmDeleteModalBtn");
  const deleteCancelBtn = document.getElementById("cancelConfirmDeleteBtn");
  const deleteSubmitBtn = document.getElementById("submitConfirmDeleteBtn");
  const deleteSubmitLabel = document.getElementById("submitConfirmDeleteLabel");

  if (deleteBackdrop && deleteForm) {
    let currentTargetSelector = "";
    let isDeleting = false;

    function closeDeleteModal() {
      deleteBackdrop.classList.remove("is-open");
      deleteBackdrop.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      currentTargetSelector = "";
      setFieldError(deleteAlert, "");
    }

    function openDeleteModal(trigger) {
      const url = trigger.dataset.deleteUrl;
      if (!url) return;

      deleteForm.action = url;
      if (deleteTitle) {
        deleteTitle.textContent = trigger.dataset.deleteTitle || "Confirm deletion";
      }
      if (deleteDesc) {
        deleteDesc.textContent =
          trigger.dataset.deleteDesc ||
          "Are you sure you want to delete this item? This action cannot be undone.";
      }
      const itemPreview = trigger.dataset.deleteItem || "";
      if (deletePreview) {
        deletePreview.textContent = itemPreview;
        deletePreview.hidden = !itemPreview;
      }
      currentTargetSelector = trigger.dataset.deleteTarget || "";
      setFieldError(deleteAlert, "");

      deleteBackdrop.classList.add("is-open");
      deleteBackdrop.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      if (deleteCancelBtn) {
        setTimeout(() => deleteCancelBtn.focus(), 50);
      }
    }

    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-delete-url]");
      if (!trigger) return;
      e.preventDefault();
      openDeleteModal(trigger);
    });

    if (deleteCloseBtn) deleteCloseBtn.addEventListener("click", closeDeleteModal);
    if (deleteCancelBtn) deleteCancelBtn.addEventListener("click", closeDeleteModal);

    // Only allow Escape to cancel (never delete); backdrop click intentionally does not dismiss destructive dialog
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && deleteBackdrop.classList.contains("is-open")) {
        closeDeleteModal();
      }
    });

    deleteForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (isDeleting) return;
      isDeleting = true;
      if (deleteSubmitBtn) deleteSubmitBtn.disabled = true;
      if (deleteSubmitLabel) deleteSubmitLabel.textContent = "Deleting...";
      setFieldError(deleteAlert, "");

      try {
        const formData = new FormData(deleteForm);
        const res = await fetch(deleteForm.action, {
          method: "POST",
          body: formData,
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            "X-CSRFToken": getCsrfToken(deleteForm),
          },
          credentials: "same-origin",
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          setFieldError(deleteAlert, data.error || "Could not delete item.");
          return;
        }

        if (data.redirect_url) {
          window.location.href = data.redirect_url;
          return;
        }

        if (currentTargetSelector) {
          const targetEl = document.querySelector(currentTargetSelector);
          if (targetEl) targetEl.remove();
        }

        const roomMsgCountEl = document.getElementById("sbRoomMessagesCount");
        if (roomMsgCountEl && typeof data.room_messages_count === "number") {
          const c = data.room_messages_count;
          roomMsgCountEl.textContent = `${c} message${c === 1 ? "" : "s"}`;
          if (c === 0) {
            const threadEl = document.getElementById("sbMessageThread");
            if (threadEl && !threadEl.querySelector(".sb-thread-empty")) {
              threadEl.innerHTML = `
                <div class="sb-thread-empty">
                  <div class="sb-thread-empty__icon" aria-hidden="true">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                    </svg>
                  </div>
                  <h3>No messages yet</h3>
                  <p>Start the conversation by sharing a question or what you're working on.</p>
                </div>
              `;
            }
          }
        }

        const profileRepliesEl = document.getElementById("sbProfileRepliesCount");
        if (profileRepliesEl) {
          const prev = parseInt(profileRepliesEl.textContent || "0", 10);
          if (!Number.isNaN(prev) && prev > 0) {
            profileRepliesEl.textContent = String(prev - 1);
          }
        }

        closeDeleteModal();
      } catch (_) {
        setFieldError(deleteAlert, "Something went wrong while deleting. Please try again.");
      } finally {
        isDeleting = false;
        if (deleteSubmitBtn) deleteSubmitBtn.disabled = false;
        if (deleteSubmitLabel) deleteSubmitLabel.textContent = "Delete";
      }
    });
  }

  // ========== Edit Room Modal ==========
  const editRoomOpenBtn = document.getElementById("openEditRoomModalBtn");
  const editRoomBackdrop = document.getElementById("editRoomModalBackdrop");
  const editRoomForm = document.getElementById("editRoomForm");
  const editRoomCloseBtn = document.getElementById("closeEditRoomModalBtn");
  const editRoomCancelBtn = document.getElementById("cancelEditRoomBtn");
  const editRoomSubmitBtn = document.getElementById("submitEditRoomBtn");
  const editRoomSubmitLabel = document.getElementById("submitEditRoomLabel");
  const editRoomAlert = document.getElementById("editRoomFormAlert");
  const editRoomName = document.getElementById("editRoomName");
  const editRoomTopic = document.getElementById("editRoomTopic");
  const editRoomDesc = document.getElementById("editRoomDescription");
  const errEditName = document.getElementById("errorEditRoomName");
  const errEditTopic = document.getElementById("errorEditRoomTopic");
  const errEditDesc = document.getElementById("errorEditRoomDescription");

  if (editRoomOpenBtn && editRoomBackdrop && editRoomForm) {
    let isSavingRoom = false;

    function clearEditRoomErrors() {
      [errEditName, errEditTopic, errEditDesc, editRoomAlert].forEach((el) => setFieldError(el, ""));
    }

    function openEditRoomModal() {
      clearEditRoomErrors();
      editRoomBackdrop.classList.add("is-open");
      editRoomBackdrop.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      if (editRoomName) setTimeout(() => editRoomName.focus(), 50);
    }

    function closeEditRoomModal() {
      editRoomBackdrop.classList.remove("is-open");
      editRoomBackdrop.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
    }

    editRoomOpenBtn.addEventListener("click", openEditRoomModal);
    if (editRoomCloseBtn) editRoomCloseBtn.addEventListener("click", closeEditRoomModal);
    if (editRoomCancelBtn) editRoomCancelBtn.addEventListener("click", closeEditRoomModal);
    editRoomBackdrop.addEventListener("click", (e) => {
      if (e.target === editRoomBackdrop) closeEditRoomModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && editRoomBackdrop.classList.contains("is-open")) {
        closeEditRoomModal();
      }
    });

    editRoomForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (isSavingRoom) return;
      clearEditRoomErrors();

      const nameVal = (editRoomName ? editRoomName.value : "").trim();
      const topicVal = (editRoomTopic ? editRoomTopic.value : "").trim();
      let hasError = false;
      if (!nameVal) {
        setFieldError(errEditName, "Room name is required.");
        hasError = true;
      }
      if (!topicVal) {
        setFieldError(errEditTopic, "Please select or enter a topic.");
        hasError = true;
      }
      if (hasError) return;

      isSavingRoom = true;
      if (editRoomSubmitBtn) editRoomSubmitBtn.disabled = true;
      if (editRoomSubmitLabel) editRoomSubmitLabel.textContent = "Saving...";

      try {
        const formData = new FormData(editRoomForm);
        const res = await fetch(editRoomForm.action, {
          method: "POST",
          body: formData,
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            "X-CSRFToken": getCsrfToken(editRoomForm),
          },
          credentials: "same-origin",
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          const errors = data.errors || {};
          setFieldError(errEditName, errors.name);
          setFieldError(errEditTopic, errors.topic);
          setFieldError(errEditDesc, errors.description);
          if (!errors.name && !errors.topic && !errors.description) {
            setFieldError(editRoomAlert, data.error || "Could not update room.");
          }
          return;
        }

        if (data.room) {
          const titleEl = document.getElementById("sbRoomHeroTitle");
          const descEl = document.getElementById("sbRoomHeroDesc");
          const topicNameEl = document.getElementById("sbRoomHeroTopicName");
          const topicLinkEl = document.getElementById("sbRoomHeroTopicLink");

          if (titleEl) titleEl.textContent = data.room.name;
          if (descEl) {
            if (data.room.description) {
              descEl.textContent = data.room.description;
              descEl.classList.remove("sb-room-hero__desc--muted");
            } else {
              descEl.textContent = "Open study session — ask questions, share resources, and learn together.";
              descEl.classList.add("sb-room-hero__desc--muted");
            }
          }
          if (topicNameEl) topicNameEl.textContent = data.room.topic_name;
          if (topicLinkEl && data.room.topic_url) topicLinkEl.href = data.room.topic_url;
        }

        closeEditRoomModal();
      } catch (_) {
        setFieldError(editRoomAlert, "Something went wrong while saving. Please try again.");
      } finally {
        isSavingRoom = false;
        if (editRoomSubmitBtn) editRoomSubmitBtn.disabled = false;
        if (editRoomSubmitLabel) editRoomSubmitLabel.textContent = "Save changes";
      }
    });
  }

  // ========== Edit Profile Modal ==========
  const editProfileBackdrop = document.getElementById("editProfileModalBackdrop");
  const editProfileForm = document.getElementById("editProfileForm");
  const editProfileCloseBtn = document.getElementById("closeEditProfileModalBtn");
  const editProfileCancelBtn = document.getElementById("cancelEditProfileBtn");
  const editProfileSubmitBtn = document.getElementById("submitEditProfileBtn");
  const editProfileSubmitLabel = document.getElementById("submitEditProfileLabel");
  const editProfileAlert = document.getElementById("editProfileFormAlert");
  const editProfileAvatarInput = document.getElementById("editProfileAvatar");
  const editProfileAvatarPreview = document.getElementById("editProfileAvatarPreview");
  const editProfileName = document.getElementById("editProfileName");
  const editProfileUsername = document.getElementById("editProfileUsername");
  const editProfileEmail = document.getElementById("editProfileEmail");
  const editProfileBio = document.getElementById("editProfileBio");

  const errProfileAvatar = document.getElementById("errorProfileAvatar");
  const errProfileName = document.getElementById("errorProfileName");
  const errProfileUsername = document.getElementById("errorProfileUsername");
  const errProfileEmail = document.getElementById("errorProfileEmail");
  const errProfileBio = document.getElementById("errorProfileBio");

  if (editProfileBackdrop && editProfileForm) {
    let isSavingProfile = false;

    function clearEditProfileErrors() {
      [errProfileAvatar, errProfileName, errProfileUsername, errProfileEmail, errProfileBio, editProfileAlert].forEach(
        (el) => setFieldError(el, "")
      );
    }

    function openEditProfileModal() {
      clearEditProfileErrors();
      editProfileBackdrop.classList.add("is-open");
      editProfileBackdrop.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      if (editProfileName) setTimeout(() => editProfileName.focus(), 50);
    }

    function closeEditProfileModal() {
      editProfileBackdrop.classList.remove("is-open");
      editProfileBackdrop.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
    }

    document.querySelectorAll("[data-open-edit-profile]").forEach((btn) => {
      btn.addEventListener("click", openEditProfileModal);
    });

    if (editProfileCloseBtn) editProfileCloseBtn.addEventListener("click", closeEditProfileModal);
    if (editProfileCancelBtn) editProfileCancelBtn.addEventListener("click", closeEditProfileModal);
    editProfileBackdrop.addEventListener("click", (e) => {
      if (e.target === editProfileBackdrop) closeEditProfileModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && editProfileBackdrop.classList.contains("is-open")) {
        closeEditProfileModal();
      }
    });

    if (editProfileAvatarInput && editProfileAvatarPreview) {
      editProfileAvatarInput.addEventListener("change", () => {
        const file = editProfileAvatarInput.files && editProfileAvatarInput.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
          editProfileAvatarPreview.innerHTML = `<img src="${ev.target.result}" alt="Avatar preview" />`;
        };
        reader.readAsDataURL(file);
      });
    }

    editProfileForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (isSavingProfile) return;
      clearEditProfileErrors();

      const usernameVal = (editProfileUsername ? editProfileUsername.value : "").trim();
      if (!usernameVal) {
        setFieldError(errProfileUsername, "Username is required.");
        return;
      }

      isSavingProfile = true;
      if (editProfileSubmitBtn) editProfileSubmitBtn.disabled = true;
      if (editProfileSubmitLabel) editProfileSubmitLabel.textContent = "Saving...";

      try {
        const formData = new FormData(editProfileForm);
        const res = await fetch(editProfileForm.action, {
          method: "POST",
          body: formData,
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            "X-CSRFToken": getCsrfToken(editProfileForm),
          },
          credentials: "same-origin",
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          const errors = data.errors || {};
          setFieldError(errProfileAvatar, errors.avatar);
          setFieldError(errProfileName, errors.name);
          setFieldError(errProfileUsername, errors.username);
          setFieldError(errProfileEmail, errors.email);
          setFieldError(errProfileBio, errors.bio);
          if (!Object.keys(errors).length) {
            setFieldError(editProfileAlert, data.error || "Could not update profile.");
          }
          return;
        }

        if (data.profile) {
          const p = data.profile;
          const displayNameEl = document.getElementById("sbProfileDisplayName");
          const handleEl = document.getElementById("sbProfileHandle");
          const bioEl = document.getElementById("sbProfileBio");
          const navNameEl = document.getElementById("sbNavUserName");

          if (displayNameEl) displayNameEl.textContent = p.name || p.username;
          if (handleEl) handleEl.textContent = `@${p.username}`;
          if (bioEl) bioEl.textContent = p.bio || "No bio yet.";
          if (navNameEl) navNameEl.textContent = p.username;
          document.querySelectorAll(".sb-profile-username-ref").forEach((el) => {
            el.textContent = p.username;
          });

          if (p.avatar_url) {
            const avatarBtn = document.querySelector("[data-open-edit-profile].sb-profile-avatar");
            if (avatarBtn) {
              avatarBtn.innerHTML = `<img id="sbProfileAvatarImg" src="${escapeHtml(p.avatar_url)}" alt="${escapeHtml(p.name || p.username)}" />`;
            }
            const navAvatar = document.getElementById("sbNavUserAvatar");
            if (navAvatar) {
              navAvatar.innerHTML = `<img src="${escapeHtml(p.avatar_url)}" alt="${escapeHtml(p.username)}" />`;
            }
          }
        }

        closeEditProfileModal();
      } catch (_) {
        setFieldError(editProfileAlert, "Something went wrong while updating your profile.");
      } finally {
        isSavingProfile = false;
        if (editProfileSubmitBtn) editProfileSubmitBtn.disabled = false;
        if (editProfileSubmitLabel) editProfileSubmitLabel.textContent = "Save changes";
      }
    });
  }
})();
