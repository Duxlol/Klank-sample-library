import { FolderChooser } from "../imports/FolderChooser";

interface Props {
  count: number;
  /** Whether the list shows only the missing sounds. */
  open: boolean;
  importing: boolean;
  onShow: () => void;
  onClose: () => void;
  onChoose: (folder: Promise<string | null>) => void;
}

const BUTTON = "h-9 rounded-lg bg-raised px-3 whitespace-nowrap hover:bg-selected";

/** Says that files are gone, and looks for them in another folder. */
export function MissingNotice({ count, open, importing, onShow, onClose, onChoose }: Props) {
  if (count === 0 && !open) return null;
  return (
    <section aria-label="Missing files" className="flex flex-col gap-2 px-5 pt-3">
      <div className="flex items-center gap-3">
        <p className="flex-1 font-semibold">{describe(count)}</p>
        <button onClick={open ? onClose : onShow} className={BUTTON}>
          {open ? "Back to all sounds" : "Show them"}
        </button>
      </div>
      {open && count > 0 && (
        <>
          <p className="text-sm text-soft">
            Choose the folder they are in now. The app checks that each one is the same sound, and
            keeps its tags, favorites and collections. Other new sounds in that folder are added
            too.
          </p>
          <div className="self-start">
            <FolderChooser
              label="Look in a folder"
              className="h-9 rounded-lg bg-ink px-4 font-semibold text-window disabled:opacity-50"
              disabled={importing}
              onChoose={onChoose}
            />
          </div>
        </>
      )}
    </section>
  );
}

function describe(count: number): string {
  if (count === 0) return "Every sound is where it should be";
  if (count === 1) return "1 sound is not where it used to be";
  return `${count.toLocaleString("en")} sounds are not where they used to be`;
}
