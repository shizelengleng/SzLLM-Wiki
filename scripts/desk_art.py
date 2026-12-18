"""Inline landscape for the study desk. No external assets or animation loop."""
def landscape(done,total):
    x=round(50+460*min(done/max(total,1),1))
    ticks=''.join(f'<path d="M{i} 201v{8 if i%46==4 else 4}"/>' for i in range(50,511,23))
    return f"""<svg class="desk-art" viewBox="0 0 560 250" aria-hidden="true">
    <defs>
      <linearGradient id="mist" x2="0" y2="1"><stop stop-color="var(--ridge)"/><stop offset="1" stop-color="var(--sky)"/></linearGradient>
      <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(24)"><path d="M0 0v4" stroke="var(--sky)" opacity=".6"/></pattern>
    </defs>
    <g fill="none" stroke="var(--ridge)" opacity=".5"><circle cx="332" cy="113" r="102"/><circle cx="332" cy="113" r="93" stroke-dasharray="1 5"/><path d="M332 3v182M205 113h251"/></g>
    <circle class="desk-sun" cx="332" cy="113" r="70" fill="var(--sun)"/>
    <g fill="none" stroke="var(--near)" stroke-width="1.6" class="desk-birds"><path d="M191 81q7-3 12 3 3-8 11-8m4-14q5-1 8 3 4-6 9-5m-75 40q5-3 9 1 3-6 8-6"/></g>
    <path fill="url(#mist)" d="M0 181 94 144 133 148 236 98 264 112 280 106 349 144 413 106 436 111 477 91 560 148V200H0Z"/>
    <path fill="url(#hatch)" d="M236 98 184 164 99 165ZM477 91 420 168 345 153Z"/>
    <path fill="var(--ridge)" d="M0 177Q80 150 148 154L201 137 288 164 413 131 477 157 560 111V202H0Z"/>
    <path fill="var(--near)" d="M0 140Q74 129 159 167T342 177Q439 130 560 145V191H0Z"/>
    <path fill="var(--sky)" d="M0 173Q140 161 261 193Q401 153 560 174V256H0Z"/>
    <g fill="none" stroke="var(--near)" stroke-width="2"><path d="M122 171Q203 165 261 190Q322 164 399 170M141 166Q197 161 261 190Q328 160 381 166"/></g>
    <g class="desk-meter" stroke="var(--near)">{ticks}<path d="M50 198H510" opacity=".35"/><path d="M50 198H{x}" stroke-width="3"/><circle cx="{x}" cy="198" r="5" fill="var(--sun)"/></g></svg>"""
