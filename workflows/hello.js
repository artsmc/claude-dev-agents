// hello.js - Trivial probe script proving workflows/ is linked and invocable
// via the Workflow tool (either by registry name or by scriptPath).
export const meta = {
  name: 'hello',
  description: 'Trivial probe workflow proving workflows/ resolves and runs',
  phases: [{ title: 'Greet' }],
}
phase('Greet')
log('hello from workflows/')
return { greeting: 'hello from workflows/' }
