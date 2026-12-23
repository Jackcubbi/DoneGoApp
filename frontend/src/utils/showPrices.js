// "Näytä hinnat": whether reports are shown with prices, remembered on this device.
import { reactive, watch } from "vue";

const KEY = "donego.showPrices";
const read = () => {
  try {
    return localStorage.getItem(KEY) !== "0";
  } catch {
    return true;
  }
};

// Bind with v-model="priceView.show" (a property, so templates can assign it)
export const priceView = reactive({ show: read() });

watch(
  () => priceView.show,
  (on) => {
    try {
      localStorage.setItem(KEY, on ? "1" : "0");
    } catch {
      /* private mode: just not remembered */
    }
  },
);
