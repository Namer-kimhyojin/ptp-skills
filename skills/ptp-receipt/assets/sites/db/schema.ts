import {sqliteTable, text, integer, blob, primaryKey} from 'drizzle-orm/sqlite-core';

export const objects=sqliteTable('objects',{
  name:text('name').primaryKey(),
  etag:text('etag').notNull().unique(),
  size:integer('size').notNull(),
  parts:integer('parts').notNull()
});
export const pieces=sqliteTable('pieces',{
  etag:text('etag').notNull().references(()=>objects.etag,{onDelete:'cascade',onUpdate:'cascade'}),
  part:integer('part').notNull(),
  data:blob('data').notNull()
},t=>[primaryKey({columns:[t.etag,t.part]})]);
