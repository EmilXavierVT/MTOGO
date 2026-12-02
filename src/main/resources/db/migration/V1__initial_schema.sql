-- Initial MTOGO PostgreSQL schema. Existing installations are explicitly baselined at version 1.
-- Applied versioned migrations are immutable; add a new migration for later changes.

CREATE TABLE public.complaints (
    id uuid NOT NULL,
    message character varying(255) NOT NULL,
    user_id uuid NOT NULL
);

CREATE TABLE public.deliveries (
    id uuid NOT NULL,
    deliverytime timestamp(6) without time zone,
    status character varying(255) NOT NULL,
    courier_id uuid NOT NULL,
    order_id uuid NOT NULL,
    claimedtime timestamp(6) without time zone,
    pickuptime timestamp(6) without time zone,
    earned_bonus numeric(12,2),
    CONSTRAINT deliveries_status_check CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'ACCEPTED'::character varying, 'REJECTED'::character varying, 'UNDER_DELIVERY'::character varying, 'DELIVERED'::character varying, 'CANCELLED'::character varying, 'CLAIMED'::character varying, 'READY_FOR_DELIVERY'::character varying])::text[])))
);

CREATE TABLE public.feedback (
    id uuid NOT NULL,
    courierrating integer NOT NULL,
    foodrating integer NOT NULL,
    overallexperiencerating integer NOT NULL,
    delivery_id uuid NOT NULL,
    CONSTRAINT ck_feedback_ratings CHECK ((((foodrating >= 1) AND (foodrating <= 5)) AND ((overallexperiencerating >= 1) AND (overallexperiencerating <= 5)) AND ((courierrating >= 1) AND (courierrating <= 5))))
);

CREATE TABLE public.menues (
    id uuid NOT NULL,
    name character varying(255) NOT NULL,
    restaurant_id uuid NOT NULL,
    nameen character varying(255)
);

CREATE TABLE public.orderline (
    id uuid NOT NULL,
    linetotal numeric(38,2),
    productid uuid,
    productname character varying(255),
    quantity integer NOT NULL,
    unitprice numeric(38,2),
    order_id uuid NOT NULL,
    productnameen character varying(255)
);

CREATE TABLE public.orders (
    id uuid NOT NULL,
    commission numeric(12,2) NOT NULL,
    customer_name character varying(255) NOT NULL,
    customer_phone character varying(255) NOT NULL,
    delivery_address character varying(255) NOT NULL,
    net_amount numeric(13,3) NOT NULL,
    ordertime timestamp(6) without time zone NOT NULL,
    status character varying(255) NOT NULL,
    totalprice numeric(12,2) NOT NULL,
    customer_id uuid NOT NULL,
    restaurant_id uuid NOT NULL,
    refunded_amount numeric(12,2),
    refunded_at timestamp(6) without time zone,
    CONSTRAINT orders_status_check CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'ACCEPTED'::character varying, 'REJECTED'::character varying, 'UNDER_DELIVERY'::character varying, 'DELIVERED'::character varying, 'CANCELLED'::character varying, 'CLAIMED'::character varying, 'READY_FOR_DELIVERY'::character varying])::text[])))
);

CREATE TABLE public.products (
    id uuid NOT NULL,
    available boolean DEFAULT true NOT NULL,
    description_da text,
    description_en text,
    name character varying(255) NOT NULL,
    name_en character varying(255),
    price numeric(12,2) NOT NULL,
    menu_id uuid NOT NULL
);

CREATE TABLE public.restaurants (
    id uuid NOT NULL,
    address character varying(255) NOT NULL,
    name character varying(255) NOT NULL,
    rating double precision,
    owner_id uuid NOT NULL,
    descriptionda text,
    descriptionen text,
    nameen character varying(255)
);

CREATE TABLE public.users (
    dtype character varying(31) NOT NULL,
    id uuid NOT NULL,
    createdat timestamp(6) with time zone NOT NULL,
    email character varying(255),
    name character varying(255) NOT NULL,
    passwordhash character varying(255) NOT NULL,
    role character varying(255) NOT NULL,
    bonus double precision,
    rating double precision,
    address character varying(255),
    wallet double precision,
    CONSTRAINT users_dtype_check CHECK (((dtype)::text = ANY ((ARRAY['User'::character varying, 'Courier'::character varying, 'Customer'::character varying, 'Admin'::character varying])::text[]))),
    CONSTRAINT users_role_check CHECK (((role)::text = ANY ((ARRAY['CUSTOMER'::character varying, 'COURIER'::character varying, 'RESTAURANT_OWNER'::character varying, 'ADMIN'::character varying])::text[])))
);

ALTER TABLE ONLY public.complaints
    ADD CONSTRAINT complaints_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.deliveries
    ADD CONSTRAINT deliveries_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.menues
    ADD CONSTRAINT menues_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.orderline
    ADD CONSTRAINT orderline_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.restaurants
    ADD CONSTRAINT restaurants_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT uk6dotkott2kjsp8vw4d0m25fb7 UNIQUE (email);

ALTER TABLE ONLY public.deliveries
    ADD CONSTRAINT ukk36n9p5v7dd96hpgkwybvbogt UNIQUE (order_id);

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT ukoob53jucwg19bmjv61nfjw6bb UNIQUE (delivery_id);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT fk2m9qulf12xm537bku3jnrrbup FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(id);

ALTER TABLE ONLY public.menues
    ADD CONSTRAINT fk2pr6dy22yjtoita4mb9kcfcdc FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(id);

ALTER TABLE ONLY public.deliveries
    ADD CONSTRAINT fk7isx0rnbgqr1dcofd5putl6jw FOREIGN KEY (order_id) REFERENCES public.orders(id);

ALTER TABLE ONLY public.complaints
    ADD CONSTRAINT fk83j5gqkd7ku4vc908g4rtmglr FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.orderline
    ADD CONSTRAINT fkaj5pq8g5hqcmmdwtai4d16i96 FOREIGN KEY (order_id) REFERENCES public.orders(id);

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT fkc0payodes6lenicx81x1y5w9h FOREIGN KEY (delivery_id) REFERENCES public.deliveries(id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT fklif0vfj9x6ff4mrvv4nlybvv6 FOREIGN KEY (menu_id) REFERENCES public.menues(id);

ALTER TABLE ONLY public.restaurants
    ADD CONSTRAINT fkp5mmmypepihvmkdb83qwugr4d FOREIGN KEY (owner_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.deliveries
    ADD CONSTRAINT fkqji5t8v33hktbswhyr7o2hw6t FOREIGN KEY (courier_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT fksjfs85qf6vmcurlx43cnc16gy FOREIGN KEY (customer_id) REFERENCES public.users(id);
