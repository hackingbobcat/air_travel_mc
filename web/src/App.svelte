<script>
  import { onMount } from 'svelte'
  import FlightRow from './lib/FlightRow.svelte'
  import { fetchOptions, submitFlights, pollJob } from './lib/api.js'

  let airports = $state([])
  let routeMap = $state({})
  let flights  = $state([newFlight()])
  let status   = $state('idle')   // idle | loading | submitting | polling | done | error
  let result   = $state(null)
  let errorMsg = $state('')
  let pollInterval = null

  function newFlight() {
    return { origin: '', destination: '', airline: '', cabin: 'Economy' }
  }

  onMount(async () => {
    status = 'loading'
    try {
      const opts = await fetchOptions()
      airports = opts.airports
      routeMap = opts.route_map
      status = 'idle'
    } catch (e) {
      errorMsg = `Failed to load options: ${e.message}`
      status = 'error'
    }
  })

  function addFlight() {
    flights = [...flights, newFlight()]
  }

  function removeFlight(i) {
    flights = flights.filter((_, idx) => idx !== i)
    if (flights.length === 0) flights = [newFlight()]
  }

  function reset() {
    clearInterval(pollInterval)
    flights  = [newFlight()]
    result   = null
    errorMsg = ''
    status   = 'idle'
  }

  function isComplete(flight) {
    return flight.origin && flight.destination && flight.airline && flight.cabin
  }

  let allComplete = $derived(flights.every(isComplete))

  async function handleSubmit() {
    status = 'submitting'
    result = null
    errorMsg = ''
    try {
      const { job_id } = await submitFlights(flights)
      status = 'polling'
      pollInterval = setInterval(async () => {
        try {
          const job = await pollJob(job_id)
          if (job.status === 'completed') {
            clearInterval(pollInterval)
            result = job
            status = 'done'
          } else if (job.status === 'failed') {
            clearInterval(pollInterval)
            errorMsg = job.error ?? 'Calculation failed.'
            status = 'error'
          }
        } catch (e) {
          clearInterval(pollInterval)
          errorMsg = e.message
          status = 'error'
        }
      }, 2000)
    } catch (e) {
      errorMsg = e.message
      status = 'error'
    }
  }

  let busy = $derived(status === 'submitting' || status === 'polling')
</script>

<main>
  <header>
    <h1>AirEmit</h1>
    <p class="subtitle">See how your flights compare to US domestic travelers</p>
  </header>

  {#if status === 'loading'}
    <p class="hint">Loading options…</p>
  {:else}
    <section class="flights-section">
      {#each flights as flight, i (i)}
        <FlightRow
          bind:flight={flights[i]}
          {airports}
          {routeMap}
          index={i}
          onRemove={() => removeFlight(i)}
        />
      {/each}

      <button class="add-btn" onclick={addFlight} disabled={busy}>
        + Add flight
      </button>
    </section>

    <div class="actions">
      <button
        class="submit-btn"
        onclick={handleSubmit}
        disabled={busy || !allComplete}
      >
        {#if busy}Calculating…{:else}Compare emissions{/if}
      </button>

      {#if status !== 'idle' && status !== 'loading'}
        <button class="reset-btn" onclick={reset} disabled={busy}>Reset</button>
      {/if}
    </div>

    {#if status === 'polling' || status === 'submitting'}
      <div class="status-bar">
        <span class="spinner" aria-label="loading"></span>
        Calculating your emissions…
      </div>
    {/if}

    {#if status === 'done' && result}
      <div class="result-card">
        <div class="result-headline">
          <span class="pct">{result.percentile}%</span>
          of US travelers have higher annual emissions
        </div>
        <div class="result-detail">
          Your {result.flights_count} round-trip
          {result.flights_count === 1 ? 'flight' : 'flights'} emit
          <strong>{result.total_emissions_kg.toLocaleString()} kg CO₂</strong>.
        </div>
        {#if result.resolved_aircraft?.length}
          <div class="result-aircraft">
            Aircraft used: {result.resolved_aircraft.join(', ')}
          </div>
        {/if}
      </div>
    {/if}

    {#if status === 'error'}
      <div class="error-card">
        <strong>Error:</strong> {errorMsg}
      </div>
    {/if}
  {/if}
</main>

<style>
  :global(*, *::before, *::after) { box-sizing: border-box; margin: 0; padding: 0; }
  :global(body) {
    font-family: system-ui, sans-serif;
    background: #f9fafb;
    color: #111827;
    padding: 2rem 1rem;
  }

  main {
    max-width: 780px;
    margin: 0 auto;
  }

  header { margin-bottom: 2rem; }
  h1 { font-size: 2rem; font-weight: 700; color: #1d4ed8; }
  .subtitle { color: #6b7280; margin-top: 0.25rem; }

  .flights-section { background: #fff; border-radius: 8px; padding: 1rem; box-shadow: 0 1px 3px rgba(0,0,0,.08); }

  .add-btn {
    margin-top: 0.75rem;
    padding: 0.4rem 0.9rem;
    background: none;
    border: 1px dashed #93c5fd;
    border-radius: 4px;
    color: #2563eb;
    cursor: pointer;
    font-size: 0.85rem;
  }
  .add-btn:hover:not(:disabled) { background: #eff6ff; }
  .add-btn:disabled { opacity: 0.4; cursor: not-allowed; }

  .actions { display: flex; gap: 0.75rem; margin-top: 1.25rem; align-items: center; }

  .submit-btn {
    padding: 0.6rem 1.4rem;
    background: #1d4ed8;
    color: #fff;
    border: none;
    border-radius: 6px;
    font-size: 1rem;
    cursor: pointer;
    font-weight: 500;
  }
  .submit-btn:hover:not(:disabled) { background: #1e40af; }
  .submit-btn:disabled { opacity: 0.5; cursor: not-allowed; }

  .reset-btn {
    padding: 0.6rem 1rem;
    background: none;
    border: 1px solid #d1d5db;
    border-radius: 6px;
    font-size: 0.9rem;
    cursor: pointer;
    color: #374151;
  }
  .reset-btn:hover:not(:disabled) { background: #f3f4f6; }
  .reset-btn:disabled { opacity: 0.4; cursor: not-allowed; }

  .status-bar {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-top: 1rem;
    color: #6b7280;
    font-size: 0.9rem;
  }

  .spinner {
    display: inline-block;
    width: 16px;
    height: 16px;
    border: 2px solid #d1d5db;
    border-top-color: #1d4ed8;
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  .result-card {
    margin-top: 1.5rem;
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
    padding: 1.25rem 1.5rem;
  }
  .result-headline {
    font-size: 1.1rem;
    margin-bottom: 0.5rem;
    color: #1e3a8a;
  }
  .pct {
    font-size: 2.5rem;
    font-weight: 700;
    color: #1d4ed8;
    margin-right: 0.35rem;
  }
  .result-detail { color: #374151; margin-bottom: 0.4rem; }
  .result-aircraft { font-size: 0.85rem; color: #6b7280; }

  .error-card {
    margin-top: 1.25rem;
    background: #fef2f2;
    border: 1px solid #fecaca;
    border-radius: 8px;
    padding: 1rem 1.25rem;
    color: #991b1b;
  }

  .hint { color: #6b7280; margin-top: 1rem; }
</style>
