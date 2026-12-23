import { common } from "./common";
import { layout } from "./layout";
import { auth } from "./auth";
import { board } from "./board";
import { events } from "./events";
import { club } from "./club";
import { staff } from "./staff";
import { content } from "./content";
import { profiles } from "./profiles";
import { notifications } from "./notifications";
import { leaderboards } from "./leaderboards";
import { students } from "./students";
import { settings } from "./settings";

export const it = {
  ...common,
  ...layout,
  ...auth,
  ...board,
  ...events,
  ...club,
  ...staff,
  ...content,
  ...profiles,
  ...notifications,
  ...leaderboards,
  ...students,
  ...settings,
};
