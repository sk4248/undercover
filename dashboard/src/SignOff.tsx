import { useState } from "react";
import { fetchHandlers, signOff } from "./api";
import { money } from "./format";
import { useApi } from "./useApi";

/** A handler's sign-off on a large payout, which pays the claim. */
export function SignOff({
  claimId,
  payout,
}: Readonly<{ claimId: string; payout: number }>) {
  const handlers = useApi(fetchHandlers);
  const [handlerId, setHandlerId] = useState("");
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState("");

  async function submit() {
    setSending(true);
    setProblem("");
    try {
      await signOff(claimId, handlerId);
    } catch (error) {
      setProblem((error as Error).message);
      setSending(false);
    }
  }

  return (
    <form
      className="sign-off"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
    >
      <label htmlFor="handler">Signing off as</label>
      <select
        id="handler"
        value={handlerId}
        onChange={(event) => {
          setHandlerId(event.target.value);
        }}
      >
        <option value="">Choose your name</option>
        {handlers.data
          ?.filter((handler) => handler.can_approve_over_limit)
          .map((handler) => (
            <option key={handler.handler_id} value={handler.handler_id}>
              {handler.name}
            </option>
          ))}
      </select>
      <button type="submit" disabled={!handlerId || sending}>
        Sign off and pay {money(payout)}
      </button>
      {problem && <p role="alert">Not signed off. {problem}</p>}
    </form>
  );
}
