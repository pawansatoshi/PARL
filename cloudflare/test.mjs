import {test} from "node:test";
import assert from "node:assert/strict";
import worker,{deadline} from "./worker.mjs";
import {DatabaseSync} from "node:sqlite";
test("UTC signal, queue, idempotence, missing DB, fail closed and expiry",async t=>{
  const sqlite = new DatabaseSync(":memory:");
  const messages=[];
  const env={JOBS:{send:body=>messages.push({body})},DB:{prepare:sql=>({
    run:()=>sqlite.exec(sql), bind:value=>({
      first:()=>sqlite.prepare(sql).get(value), run:()=>sqlite.prepare(sql).run(value)
    })})}};
  const get=(path="/ready",method="GET")=>worker.fetch(new Request("https://example.test"+path,{method}),env);
  let now=Date.parse("2027-01-02T00:15:00Z");
  t.mock.method(Date,"now",()=>now);
  assert.equal((await get()).status,503);
  await worker.scheduled({scheduledTime:now},env);
  for(let i=0;i<2;i++)await worker.queue({messages},env);
  assert.equal(sqlite.prepare("SELECT COUNT(*) AS n FROM slots").get().n,1);
  assert.deepEqual(await (await get()).json(),{day:"2027-01-02",ready:true});
  assert.equal((await get("/ready","POST")).status,404);
  assert.equal((await get("/ready?job=1")).status,404);
  now+=86400000;
  await worker.queue({messages},env);
  assert.equal((await (await get()).json()).ready,false);
  now=deadline;
  await worker.scheduled({scheduledTime:now},env);
  assert.equal(messages.length,1);
  assert.equal((await (await get()).json()).ready,false);
});
