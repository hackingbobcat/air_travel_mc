<script>
  let { flight = $bindable(), airports, routeMap, onRemove, index } = $props()

  let destinations = $derived(
    flight.origin ? Object.keys(routeMap[flight.origin] ?? {}).sort() : []
  )

  let airlines = $derived(
    flight.origin && flight.destination
      ? [...(routeMap[flight.origin]?.[flight.destination] ?? [])].sort()
      : []
  )

  // Reset downstream selections when origin changes
  $effect(() => {
    if (flight.origin) {
      flight.destination = ''
      flight.airline = ''
    }
  })

  // Reset airline when destination changes
  $effect(() => {
    if (flight.destination) {
      flight.airline = ''
    }
  })
</script>

<div class="flight-row">
  <span class="row-label">Flight {index + 1}</span>

  <select bind:value={flight.origin}>
    <option value="">Origin</option>
    {#each airports as code}
      <option value={code}>{code}</option>
    {/each}
  </select>

  <select bind:value={flight.destination} disabled={!flight.origin}>
    <option value="">Destination</option>
    {#each destinations as code}
      <option value={code}>{code}</option>
    {/each}
  </select>

  <select bind:value={flight.airline} disabled={!flight.destination}>
    <option value="">Airline</option>
    {#each airlines as code}
      <option value={code}>{code}</option>
    {/each}
  </select>

  <select bind:value={flight.cabin}>
    <option value="Economy">Economy</option>
    <option value="Business">Business</option>
  </select>

  <button class="remove-btn" onclick={onRemove} title="Remove flight">✕</button>
</div>

<style>
  .flight-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid #e5e7eb;
  }

  .row-label {
    font-size: 0.8rem;
    color: #6b7280;
    min-width: 4.5rem;
  }

  select {
    padding: 0.4rem 0.6rem;
    border: 1px solid #d1d5db;
    border-radius: 4px;
    background: #fff;
    font-size: 0.9rem;
    cursor: pointer;
  }

  select:disabled {
    background: #f3f4f6;
    color: #9ca3af;
    cursor: not-allowed;
  }

  .remove-btn {
    padding: 0.3rem 0.6rem;
    background: none;
    border: 1px solid #e5e7eb;
    border-radius: 4px;
    color: #9ca3af;
    cursor: pointer;
    font-size: 0.8rem;
    line-height: 1;
  }

  .remove-btn:hover {
    border-color: #ef4444;
    color: #ef4444;
  }
</style>
