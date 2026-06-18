<template>
  <div v-if="visible" class="filter-popup" role="dialog" aria-modal="true">
    <div class="filter-popup__backdrop" @click="$emit('close')"></div>

    <div class="filter-popup__panel">
      <header class="filter-popup__header">
        <div>
          <h2 class="filter-popup__title">{{ title }}</h2>
          <p v-if="description" class="filter-popup__description">
            {{ description }}
          </p>
        </div>

        <button type="button" class="filter-popup__close" @click="$emit('close')">
          ×
        </button>
      </header>

      <section class="filter-popup__body">
        <slot />
      </section>

      <footer class="filter-popup__footer">
        <button type="button" class="filter-popup__button filter-popup__button--ghost" @click="$emit('reset')">
          Reset
        </button>
        <button type="button" class="filter-popup__button filter-popup__button--primary" @click="$emit('apply')">
          Apply
        </button>
      </footer>
    </div>
  </div>
</template>

<script setup>
defineProps({
  visible: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    default: 'Filters',
  },
  description: {
    type: String,
    default: '',
  },
})

defineEmits(['close', 'reset', 'apply'])
</script>

<style scoped>
.filter-popup {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.filter-popup__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.55);
  backdrop-filter: blur(6px);
}

.filter-popup__panel {
  position: relative;
  z-index: 1;
  width: min(100%, 560px);
  border-radius: 20px;
  background: #ffffff;
  box-shadow: 0 24px 80px rgba(15, 23, 42, 0.22);
  overflow: hidden;
}

.filter-popup__header,
.filter-popup__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
}

.filter-popup__header {
  border-bottom: 1px solid #e2e8f0;
}

.filter-popup__footer {
  border-top: 1px solid #e2e8f0;
  justify-content: flex-end;
}

.filter-popup__title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  color: #0f172a;
}

.filter-popup__description {
  margin: 6px 0 0;
  color: #64748b;
  font-size: 0.9375rem;
}

.filter-popup__close,
.filter-popup__button {
  border: 0;
  cursor: pointer;
  transition: transform 0.15s ease, opacity 0.15s ease, background 0.15s ease;
}

.filter-popup__close {
  width: 36px;
  height: 36px;
  border-radius: 999px;
  background: #f1f5f9;
  color: #0f172a;
  font-size: 1.5rem;
  line-height: 1;
}

.filter-popup__body {
  padding: 24px;
}

.filter-popup__button {
  min-width: 96px;
  border-radius: 12px;
  padding: 10px 16px;
  font-weight: 600;
}

.filter-popup__button--ghost {
  background: #e2e8f0;
  color: #0f172a;
}

.filter-popup__button--primary {
  background: #0f172a;
  color: #ffffff;
}

.filter-popup__button:hover,
.filter-popup__close:hover {
  transform: translateY(-1px);
}

@media (max-width: 640px) {
  .filter-popup {
    padding: 12px;
  }

  .filter-popup__header,
  .filter-popup__footer,
  .filter-popup__body {
    padding-left: 16px;
    padding-right: 16px;
  }

  .filter-popup__footer {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
